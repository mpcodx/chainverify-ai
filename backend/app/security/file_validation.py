"""Secure file upload validation: size, magic bytes, sanitization, and ClamAV scanning."""

import re
import socket
import struct
from dataclasses import dataclass
from pathlib import Path

from app.core.config import get_settings
from app.core.exceptions import ValidationError

ALLOWED_MIME_TYPES: dict[str, set[str]] = {
    "application/pdf": {".pdf"},
    "image/png": {".png"},
    "image/jpeg": {".jpg", ".jpeg"},
    "image/webp": {".webp"},
}


@dataclass(frozen=True)
class ValidatedUpload:
    sanitized_filename: str
    detected_mime_type: str
    file_size_bytes: int
    malware_scan_status: str


def sanitize_filename(filename: str) -> str:
    """Strip path traversal components and unsafe characters."""
    base = Path(filename or "document").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base).strip("._")
    if not cleaned:
        cleaned = "document"
    return cleaned[:180]


def detect_mime_from_magic_bytes(data: bytes) -> str | None:
    """Identify supported document MIME type purely from binary magic signatures."""
    if len(data) < 12:
        return None
    if data[:5] == b"%PDF-":
        return "application/pdf"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def scan_bytes_clamav(data: bytes) -> str:
    """Scan uploaded bytes using ClamAV clamd INSTREAM protocol if enabled."""
    settings = get_settings()
    if not settings.clamav_enabled:
        return "skipped"

    try:
        with socket.create_connection((settings.clamav_host, settings.clamav_port), timeout=10) as sock:
            sock.sendall(b"zINSTREAM\x00")
            chunk_size = 8192
            for idx in range(0, len(data), chunk_size):
                chunk = data[idx : idx + chunk_size]
                sock.sendall(struct.pack("!I", len(chunk)) + chunk)
            sock.sendall(struct.pack("!I", 0))
            response = sock.recv(4096).decode("utf-8", errors="ignore").strip("\x00 \r\n")
    except OSError as exc:
        raise ValidationError(
            "Malware scanner unavailable; upload rejected by fail-closed policy",
            code="SCANNER_UNAVAILABLE",
        ) from exc

    if "FOUND" in response:
        raise ValidationError("Malware detected in uploaded file", code="MALWARE_DETECTED")
    if "OK" in response:
        return "clean"
    raise ValidationError("Unexpected malware scan response", code="SCAN_ERROR")


def validate_uploaded_file(filename: str, data: bytes) -> ValidatedUpload:
    """Perform full validation without trusting client-supplied MIME or filenames."""
    settings = get_settings()
    if not data:
        raise ValidationError("Uploaded file is empty", code="EMPTY_FILE")
    if len(data) > settings.max_upload_size_bytes:
        raise ValidationError(
            f"File exceeds maximum allowed size of {settings.max_upload_size_mb} MB",
            code="FILE_TOO_LARGE",
        )

    sanitized = sanitize_filename(filename)
    detected_mime = detect_mime_from_magic_bytes(data)
    if detected_mime is None or detected_mime not in ALLOWED_MIME_TYPES:
        raise ValidationError(
            "Unsupported or mismatched file format. Supported formats: PDF, PNG, JPG, JPEG, WebP",
            code="UNSUPPORTED_FILE_TYPE",
        )

    ext = Path(sanitized).suffix.lower()
    allowed_exts = ALLOWED_MIME_TYPES[detected_mime]
    if ext not in allowed_exts:
        default_ext = sorted(allowed_exts)[0]
        stem = Path(sanitized).stem or "document"
        sanitized = f"{stem}{default_ext}"

    scan_status = scan_bytes_clamav(data)
    return ValidatedUpload(
        sanitized_filename=sanitized,
        detected_mime_type=detected_mime,
        file_size_bytes=len(data),
        malware_scan_status=scan_status,
    )
