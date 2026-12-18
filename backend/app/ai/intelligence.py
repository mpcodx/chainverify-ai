"""Modular AI Document Intelligence Service (OCR, classification, duplicate & tampering analysis).

All outputs are strictly advisory (`is_advisory_only=True`) and never override cryptographic verification.
Sensitive documents are processed locally without sending PII to external providers.
"""

import io
import logging
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Any

import pymupdf
from PIL import Image, ImageStat

logger = logging.getLogger(__name__)

CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "degree_certificate": (
        "bachelor",
        "master",
        "doctor of philosophy",
        "ph.d",
        "university",
        "degree",
        "diploma",
        "conferred",
        "commencement",
    ),
    "educational_certificate": (
        "transcript",
        "academic",
        "gpa",
        "grade",
        "semester",
        "school",
        "college",
    ),
    "employment_certificate": (
        "employment",
        "employed",
        "salary",
        "human resources",
        "designation",
        "experience letter",
        "offer letter",
    ),
    "identity_document": (
        "passport",
        "national id",
        "driver license",
        "identity card",
        "date of birth",
        "nationality",
    ),
    "training_certificate": (
        "training",
        "completion",
        "workshop",
        "bootcamp",
        "certification",
        "course",
        "cpd",
    ),
}


@dataclass
class AIAnalysisOutput:
    ocr_engine: str
    extracted_text: str
    extracted_entities: dict[str, Any]
    predicted_category: str
    category_confidence: float
    duplicate_detected: bool
    duplicate_matches: list[dict[str, Any]]
    tampering_risk_score: float
    tampering_flags: list[str]
    advisory_summary: str


def extract_text_from_bytes(file_bytes: bytes, mime_type: str) -> tuple[str, str, list[str]]:
    """Extract text locally via PyMuPDF (for PDFs) and optional Tesseract (for images/scanned PDFs)."""
    tampering_flags: list[str] = []
    if mime_type == "application/pdf":
        text_chunks: list[str] = []
        engine = "pymupdf"
        try:
            with pymupdf.open(stream=file_bytes, filetype="pdf") as pdf:
                meta = pdf.metadata or {}
                producer = (meta.get("producer") or "").lower()
                creator = (meta.get("creator") or "").lower()
                for editor in ("photoshop", "gimp", "ilovepdf", "canva", "foxit editor"):
                    if editor in producer or editor in creator:
                        tampering_flags.append(
                            f"PDF metadata references post-processing software ({producer or creator})"
                        )
                for page in pdf:
                    page_text = page.get_text("text").strip()
                    if page_text:
                        text_chunks.append(page_text)
                    else:
                        # Fallback to OCR on rasterized page if pytesseract + tesseract binary exist
                        ocr_text = _try_tesseract_on_pixmap(page.get_pixmap(dpi=150).tobytes("png"))
                        if ocr_text:
                            engine = "pymupdf+tesseract"
                            text_chunks.append(ocr_text)
            return "\n".join(text_chunks).strip(), engine, tampering_flags
        except Exception as exc:
            logger.warning("PDF parsing error: %s", exc)
            return "", "pymupdf_error", ["PDF structural parsing anomaly"]

    # Image formats
    ocr_text = _try_tesseract_on_pixmap(file_bytes)
    img_flags = _analyze_image_heuristics(file_bytes)
    return ocr_text, ("tesseract" if ocr_text else "pillow_heuristics"), img_flags


def _try_tesseract_on_pixmap(img_bytes: bytes) -> str:
    try:
        import pytesseract

        image = Image.open(io.BytesIO(img_bytes))
        return pytesseract.image_to_string(image).strip()
    except Exception:
        return ""


def _analyze_image_heuristics(img_bytes: bytes) -> list[str]:
    flags: list[str] = []
    try:
        with Image.open(io.BytesIO(img_bytes)) as img:
            exif = img.getexif()
            software = str(exif.get(305, "")).lower() if exif else ""
            if any(tool in software for tool in ("photoshop", "gimp", "paint")):
                flags.append(f"Image EXIF software tag indicates editing tool ({software})")
            rgb = img.convert("RGB")
            stat = ImageStat.Stat(rgb)
            if min(stat.stddev) < 2.0:
                flags.append("Unusually uniform pixel variance detected")
    except Exception:
        flags.append("Image container metadata inspection failed")
    return flags


def extract_entities(text: str) -> dict[str, Any]:
    cert_numbers = re.findall(
        r"(?:CERT|DOC|REG|NO|ID)[:#\s-]*([A-Z0-9-]{5,24})", text, flags=re.IGNORECASE
    )
    dates = re.findall(
        r"\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}|[A-Za-z]{3,9}\s+\d{1,2},\s+\d{4})\b",
        text,
    )
    emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    return {
        "certificate_numbers": list(dict.fromkeys(cert_numbers))[:10],
        "dates": list(dict.fromkeys(dates))[:10],
        "emails": list(dict.fromkeys(emails))[:5],
        "character_count": len(text),
    }


def classify_document(text: str, filename: str = "") -> tuple[str, float]:
    corpus = f"{filename} {text}".lower()
    scores: dict[str, int] = {}
    for category, keywords in CATEGORY_KEYWORDS.items():
        scores[category] = sum(1 for kw in keywords if kw in corpus)
    best_cat, best_score = max(scores.items(), key=lambda item: item[1])
    if best_score == 0:
        return "other", 0.35
    confidence = min(0.98, 0.45 + 0.12 * best_score)
    return best_cat, round(confidence, 2)


def detect_duplicates(
    current_sha256: str,
    current_text: str,
    current_cert_number: str | None,
    existing_records: list[dict[str, Any]],
    threshold: float = 0.85,
) -> tuple[bool, list[dict[str, Any]]]:
    matches: list[dict[str, Any]] = []
    for rec in existing_records:
        reasons: list[str] = []
        if rec.get("sha256") == current_sha256:
            reasons.append("identical_sha256_bytes")
        if (
            current_cert_number
            and rec.get("certificate_number")
            and rec["certificate_number"].strip().lower() == current_cert_number.strip().lower()
        ):
            reasons.append("matching_certificate_number")
        prev_text = rec.get("extracted_text") or ""
        if current_text and prev_text:
            ratio = SequenceMatcher(None, current_text[:2000], prev_text[:2000]).ratio()
            if ratio >= threshold:
                reasons.append(f"high_text_similarity_{ratio:.2f}")
        if reasons:
            matches.append(
                {
                    "document_id": rec.get("document_id"),
                    "public_document_id": rec.get("public_document_id"),
                    "reasons": reasons,
                }
            )
    return len(matches) > 0, matches


def run_document_intelligence(
    file_bytes: bytes,
    mime_type: str,
    filename: str,
    sha256_hex: str,
    certificate_number: str | None,
    existing_records: list[dict[str, Any]],
    similarity_threshold: float = 0.85,
) -> AIAnalysisOutput:
    extracted_text, engine, flags = extract_text_from_bytes(file_bytes, mime_type)
    entities = extract_entities(extracted_text)
    category, confidence = classify_document(extracted_text, filename=filename)
    dup_detected, dup_matches = detect_duplicates(
        current_sha256=sha256_hex,
        current_text=extracted_text,
        current_cert_number=certificate_number,
        existing_records=existing_records,
        threshold=similarity_threshold,
    )
    if dup_detected:
        flags.append(f"Potential duplicate detected across {len(dup_matches)} existing record(s)")

    risk_score = min(1.0, round(len(flags) * 0.28, 2))
    summary = (
        f"Advisory AI analysis ({engine}): classified as '{category}' (confidence {confidence:.0%}). "
        f"Extracted {len(extracted_text)} chars; detected {len(entities['certificate_numbers'])} "
        f"certificate reference(s) and {len(flags)} advisory flag(s). "
        "Note: AI findings are advisory only and never replace cryptographic blockchain verification."
    )
    return AIAnalysisOutput(
        ocr_engine=engine,
        extracted_text=extracted_text,
        extracted_entities=entities,
        predicted_category=category,
        category_confidence=confidence,
        duplicate_detected=dup_detected,
        duplicate_matches=dup_matches,
        tampering_risk_score=risk_score,
        tampering_flags=flags,
        advisory_summary=summary,
    )
