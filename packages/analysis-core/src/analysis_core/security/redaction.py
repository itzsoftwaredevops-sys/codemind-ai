"""Sensitive credential and secret redaction utilities."""

from __future__ import annotations

import re

_SECRET_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"sk-[A-Za-z0-9_-]{12,}"),
    re.compile(r"AIza[0-9A-Za-z_-]{20,}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{16,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(
        r"""(?i)(password|passwd|secret|api_key|apikey|access_token|auth_token|private_key)\s*[:=]\s*["']([^"'\n]{6,})["']"""
    ),
]


def mask_secret_value(secret: str) -> str:
    """Mask the middle of a secret while preserving minimal prefix/suffix context."""
    cleaned = secret.strip()
    if len(cleaned) <= 8:
        return "[REDACTED]"
    return f"{cleaned[:3]}****{cleaned[-3:]}"


def redact_sensitive_snippet(snippet: str, max_length: int = 240) -> str:
    """Redact potential credentials, tokens, and private keys from evidence snippets."""
    redacted = snippet
    for pattern in _SECRET_PATTERNS:
        if pattern.groups >= 2:
            redacted = pattern.sub(
                lambda m: f'{m.group(1)}="{mask_secret_value(m.group(2))}"',
                redacted,
            )
        else:
            redacted = pattern.sub(
                lambda m: mask_secret_value(m.group(0)),
                redacted,
            )
    redacted = redacted.strip()
    if len(redacted) > max_length:
        return f"{redacted[:max_length]}..."
    return redacted
