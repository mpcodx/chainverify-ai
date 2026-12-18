"""Module D: Deterministic SHA-256 Document Fingerprinting & Salted Commitment Engine.

Commitment Format (SHA256-SALTED-V1):
1. document_digest = SHA-256(raw_document_bytes)                      [32 bytes]
2. salt            = CSPRNG(32 bytes) via os.urandom(32)              [32 bytes]
3. commitment      = SHA-256(b"CHAINVERIFY_V1:" + document_digest + salt) [32 bytes]
4. document_key    = keccak256(public_document_id.encode("utf-8"))    [32 bytes]

Only `document_key` and `commitment` are submitted to the public blockchain.
"""

import hashlib
import hmac
import os

from eth_hash.auto import keccak

COMMITMENT_DOMAIN_PREFIX = b"CHAINVERIFY_V1:"
SALT_BYTE_LENGTH = 32


def compute_sha256_bytes(data: bytes) -> bytes:
    """Compute raw 32-byte SHA-256 digest of document bytes."""
    return hashlib.sha256(data).digest()


def compute_sha256_hex(data: bytes) -> str:
    """Compute lowercase 64-char hex SHA-256 digest of document bytes."""
    return hashlib.sha256(data).hexdigest()


def generate_salt() -> bytes:
    """Generate a cryptographically random 32-byte salt."""
    return os.urandom(SALT_BYTE_LENGTH)


def compute_commitment_bytes(document_digest: bytes, salt: bytes) -> bytes:
    """Compute deterministic 32-byte salted commitment from digest and salt."""
    if len(document_digest) != 32:
        raise ValueError("document_digest must be exactly 32 bytes")
    if len(salt) != SALT_BYTE_LENGTH:
        raise ValueError(f"salt must be exactly {SALT_BYTE_LENGTH} bytes")
    return hashlib.sha256(COMMITMENT_DOMAIN_PREFIX + document_digest + salt).digest()


def compute_commitment_hex(document_digest: bytes, salt: bytes) -> str:
    """Compute 0x-prefixed 32-byte hex commitment suitable for Solidity bytes32."""
    return "0x" + compute_commitment_bytes(document_digest, salt).hex()


def compute_document_key_bytes(public_document_id: str) -> bytes:
    """Compute 32-byte keccak256 key from opaque public document identifier."""
    if not public_document_id:
        raise ValueError("public_document_id must be non-empty")
    return keccak(public_document_id.encode("utf-8"))


def compute_document_key_hex(public_document_id: str) -> str:
    """Compute 0x-prefixed 32-byte hex document key for Solidity bytes32."""
    return "0x" + compute_document_key_bytes(public_document_id).hex()


def compute_reason_hash_hex(reason: str) -> str:
    """Compute 0x-prefixed 32-byte keccak256 hash of revocation reason."""
    return "0x" + keccak(reason.strip().encode("utf-8")).hex()


def verify_document_commitment(
    document_bytes: bytes,
    salt: bytes,
    expected_commitment_hex: str,
) -> tuple[bool, str, str]:
    """Recalculate digest and commitment and verify in constant time.

    Returns:
        (is_match, computed_digest_hex, computed_commitment_hex)
    """
    digest_bytes = compute_sha256_bytes(document_bytes)
    computed_commitment = compute_commitment_hex(digest_bytes, salt)
    normalized_expected = (
        expected_commitment_hex.lower()
        if expected_commitment_hex.startswith("0x")
        else f"0x{expected_commitment_hex.lower()}"
    )
    is_match = hmac.compare_digest(computed_commitment.lower(), normalized_expected)
    return is_match, digest_bytes.hex(), computed_commitment
