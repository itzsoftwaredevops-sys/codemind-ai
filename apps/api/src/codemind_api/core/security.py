"""Cryptographic hashing, JWT access tokens, and opaque token utilities."""

from __future__ import annotations

import base64
import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from cryptography.fernet import Fernet, InvalidToken

from codemind_api.config import PlatformSettings

_password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored Argon2id hash."""
    try:
        return _password_hasher.verify(password_hash, plain_password)
    except (VerificationError, InvalidHashError):
        return False


def generate_opaque_token(nbytes: int = 32) -> str:
    """Generate a URL-safe high-entropy random token."""
    return secrets.token_urlsafe(nbytes)


def hash_token(raw_token: str) -> str:
    """Return deterministic SHA-256 hex digest for storing opaque tokens."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_access_token(
    *,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    global_role: str,
    settings: PlatformSettings,
) -> str:
    """Create a signed short-lived JWT access token."""
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "sid": str(session_id),
        "role": global_role,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.access_token_expire_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str, settings: PlatformSettings) -> dict[str, Any]:
    """Decode and validate a signed JWT access token."""
    payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )
    if payload.get("type") != "access" or "sub" not in payload:
        raise jwt.InvalidTokenError("Invalid access token claims")
    return dict(payload)


def _derive_fernet(secret_key: str) -> Fernet:
    """Derive a valid 32-byte urlsafe Fernet key from APP_ENCRYPTION_KEY."""
    digest = hashlib.sha256(secret_key.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_secret(plaintext: str, settings: PlatformSettings) -> str:
    """Encrypt a sensitive credential (e.g., workspace AI key) at rest."""
    token = _derive_fernet(settings.app_encryption_key).encrypt(plaintext.encode("utf-8"))
    return token.decode("utf-8")


def decrypt_secret(ciphertext: str, settings: PlatformSettings) -> str | None:
    """Decrypt a stored credential, returning None if ciphertext is invalid."""
    if not ciphertext:
        return None
    try:
        raw = _derive_fernet(settings.app_encryption_key).decrypt(ciphertext.encode("utf-8"))
        return raw.decode("utf-8")
    except InvalidToken:
        return None


def mask_secret_hint(secret_value: str) -> str:
    """Return a masked display hint without exposing secret characters."""
    cleaned = secret_value.strip()
    if len(cleaned) <= 6:
        return "****"
    return f"{cleaned[:3]}****{cleaned[-3:]}"
