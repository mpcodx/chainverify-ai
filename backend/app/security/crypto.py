"""Cryptographic primitives: Argon2id passwords, JWT, AES-256-GCM, and opaque token helpers."""

import base64
import hashlib
import hmac
import os
import re
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError, ValidationError

_password_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=2,
    hash_len=32,
    salt_len=16,
)


def validate_password_strength(password: str) -> None:
    settings = get_settings()
    if len(password) < settings.password_min_length:
        raise ValidationError(
            f"Password must be at least {settings.password_min_length} characters long"
        )
    if not re.search(r"[A-Z]", password):
        raise ValidationError("Password must include at least one uppercase letter")
    if not re.search(r"[a-z]", password):
        raise ValidationError("Password must include at least one lowercase letter")
    if not re.search(r"\d", password):
        raise ValidationError("Password must include at least one digit")
    if not re.search(r"[^A-Za-z0-9]", password):
        raise ValidationError("Password must include at least one special character")


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def generate_opaque_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def constant_time_equals(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


def _get_aes_key() -> bytes:
    settings = get_settings()
    if settings.app_encryption_key:
        raw = base64.urlsafe_b64decode(settings.app_encryption_key.encode("utf-8"))
        if len(raw) != 32:
            raise ValueError("APP_ENCRYPTION_KEY must decode to exactly 32 bytes")
        return raw
    if settings.app_env == "production":
        raise ValueError("APP_ENCRYPTION_KEY must be configured in production")
    return hashlib.sha256(settings.jwt_secret_key.encode("utf-8")).digest()


def encrypt_bytes(plaintext: bytes) -> str:
    """Encrypt raw bytes with AES-256-GCM and return URL-safe base64 nonce||ciphertext."""
    key = _get_aes_key()
    nonce = os.urandom(12)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, None)
    return base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii")


def decrypt_bytes(token: str) -> bytes:
    """Decrypt AES-256-GCM URL-safe base64 payload."""
    key = _get_aes_key()
    raw = base64.urlsafe_b64decode(token.encode("ascii"))
    if len(raw) < 28:
        raise ValueError("Malformed encrypted payload")
    nonce, ciphertext = raw[:12], raw[12:]
    return AESGCM(key).decrypt(nonce, ciphertext, None)


def create_access_token(
    user_id: UUID,
    email: str,
    platform_role: str,
    session_id: UUID,
    expires_delta: timedelta | None = None,
) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    expire = now + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "email": email,
        "role": platform_role,
        "sid": str(session_id),
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        if payload.get("type") != "access":
            raise AuthenticationError("Invalid token type")
        return payload
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("Access token expired", code="TOKEN_EXPIRED") from exc
    except jwt.PyJWTError as exc:
        raise AuthenticationError("Invalid access token", code="INVALID_TOKEN") from exc
