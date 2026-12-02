"""Unit tests for Phase 1 cryptography, JWT tokens, and configuration safety."""

from __future__ import annotations

import uuid

import jwt
import pytest
from codemind_api.config import PlatformSettings
from codemind_api.core.security import (
    create_access_token,
    decode_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    verify_password,
)


def test_argon2_password_hash_and_verify() -> None:
    hashed = hash_password("StrongPass!2026")
    assert hashed != "StrongPass!2026"
    assert hashed.startswith("$argon2")
    assert verify_password("StrongPass!2026", hashed) is True
    assert verify_password("WrongPass!2026", hashed) is False


def test_jwt_access_token_roundtrip_and_tamper_rejection() -> None:
    settings = PlatformSettings.from_env(
        {"JWT_SECRET_KEY": "unit-test-secret-key-at-least-32-bytes"}
    )
    uid = uuid.uuid4()
    sid = uuid.uuid4()
    token = create_access_token(
        user_id=uid,
        session_id=sid,
        global_role="USER",
        settings=settings,
    )
    decoded = decode_access_token(token, settings)
    assert decoded["sub"] == str(uid)
    assert decoded["sid"] == str(sid)
    assert decoded["role"] == "USER"

    other_settings = PlatformSettings.from_env(
        {"JWT_SECRET_KEY": "different-secret-key-at-least-32-bytes"}
    )
    with pytest.raises(jwt.PyJWTError):
        decode_access_token(token, other_settings)


def test_opaque_token_hashing_is_deterministic() -> None:
    tok = generate_opaque_token(24)
    assert len(tok) >= 24
    assert hash_token(tok) == hash_token(tok)
    assert hash_token(tok) != tok


def test_dev_tokens_never_exposed_in_production() -> None:
    prod_settings = PlatformSettings.from_env(
        {"APP_ENV": "production", "DEV_EXPOSE_AUTH_TOKENS": "true"}
    )
    assert prod_settings.can_expose_dev_tokens is False

    dev_settings = PlatformSettings.from_env(
        {"APP_ENV": "development", "DEV_EXPOSE_AUTH_TOKENS": "true"}
    )
    assert dev_settings.can_expose_dev_tokens is True
