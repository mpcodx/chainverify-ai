"""Module G: QR Code Generation Service (PNG & SVG) with opaque verification URLs."""

import io
import re

import qrcode
import qrcode.image.svg

from app.core.config import get_settings
from app.core.exceptions import ValidationError

DOC_ID_PATTERN = re.compile(r"^CV-\d{4}-[A-Z0-9]{6,12}$")


def validate_public_document_id(public_document_id: str) -> str:
    cleaned = public_document_id.strip().upper()
    if not DOC_ID_PATTERN.match(cleaned):
        raise ValidationError(
            "Invalid document identifier format", code="INVALID_DOCUMENT_ID"
        )
    return cleaned


def build_verification_url(public_document_id: str) -> str:
    base = get_settings().public_verification_base_url.rstrip("/")
    return f"{base}/{public_document_id}"


def generate_qr_png(public_document_id: str, box_size: int = 10) -> bytes:
    url = build_verification_url(public_document_id)
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=2,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f172a", back_color="#ffffff")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


def generate_qr_svg(public_document_id: str) -> bytes:
    url = build_verification_url(public_document_id)
    factory = qrcode.image.svg.SvgPathImage
    img = qrcode.make(url, image_factory=factory, border=2)
    buffer = io.BytesIO()
    img.save(buffer)
    return buffer.getvalue()
