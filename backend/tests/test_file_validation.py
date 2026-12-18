"""Security tests for file upload validation (magic bytes, sanitization, size limits)."""

import pytest

from app.core.exceptions import ValidationError
from app.security.file_validation import sanitize_filename, validate_uploaded_file


def test_valid_pdf_and_png_magic_bytes():
    pdf = validate_uploaded_file("../../evil/cert.pdf", b"%PDF-1.7\n1 0 obj\n<<>>\nendobj")
    assert pdf.detected_mime_type == "application/pdf"
    assert pdf.sanitized_filename == "cert.pdf"

    png = validate_uploaded_file("badge.exe", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
    assert png.detected_mime_type == "image/png"
    assert png.sanitized_filename == "badge.png"


def test_rejects_spoofed_executable_with_pdf_extension():
    with pytest.raises(ValidationError) as exc:
        validate_uploaded_file("invoice.pdf", b"MZ\x90\x00\x03\x00\x00\x00#!/bin/sh\nrm -rf /")
    assert exc.value.code == "UNSUPPORTED_FILE_TYPE"


def test_rejects_empty_file():
    with pytest.raises(ValidationError) as exc:
        validate_uploaded_file("empty.pdf", b"")
    assert exc.value.code == "EMPTY_FILE"


def test_sanitize_filename_strips_traversal():
    assert sanitize_filename("../../../etc/passwd") == "passwd"
    assert sanitize_filename("my cert (final)!.pdf") == "my_cert__final__.pdf"
