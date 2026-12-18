"""Unit tests for Module D: SHA-256 Document Hashing & Commitment Engine."""

from app.security.hashing import (
    compute_commitment_hex,
    compute_document_key_hex,
    compute_sha256_bytes,
    generate_salt,
    verify_document_commitment,
)


def test_same_file_produces_same_digest():
    payload = b"%PDF-1.4\nSample Degree Certificate Content\n"
    d1 = compute_sha256_bytes(payload)
    d2 = compute_sha256_bytes(payload)
    assert len(d1) == 32
    assert d1 == d2


def test_modified_file_produces_different_digest_and_fails_verification():
    original = b"%PDF-1.4\nGrade: A+\n"
    tampered = b"%PDF-1.4\nGrade: A-\n"
    salt = generate_salt()
    commitment = compute_commitment_hex(compute_sha256_bytes(original), salt)

    ok_orig, _, _ = verify_document_commitment(original, salt, commitment)
    ok_tamp, _, _ = verify_document_commitment(tampered, salt, commitment)
    assert ok_orig is True
    assert ok_tamp is False


def test_incorrect_salt_fails_verification():
    payload = b"%PDF-1.4\nOfficial Transcript\n"
    salt_real = generate_salt()
    salt_wrong = generate_salt()
    commitment = compute_commitment_hex(compute_sha256_bytes(payload), salt_real)

    ok_wrong, _, _ = verify_document_commitment(payload, salt_wrong, commitment)
    assert ok_wrong is False


def test_different_document_produces_different_commitment():
    salt = generate_salt()
    c1 = compute_commitment_hex(compute_sha256_bytes(b"doc-one"), salt)
    c2 = compute_commitment_hex(compute_sha256_bytes(b"doc-two"), salt)
    assert c1 != c2
    assert c1.startswith("0x") and len(c1) == 66


def test_document_key_is_32_bytes_hex():
    k1 = compute_document_key_hex("CV-2026-ABCDEF12")
    k2 = compute_document_key_hex("CV-2026-ABCDEF12")
    assert k1 == k2
    assert k1.startswith("0x") and len(k1) == 66
