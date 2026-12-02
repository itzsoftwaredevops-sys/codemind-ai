"""Deterministic programming language and support-tier detection."""

from __future__ import annotations

import enum
from pathlib import PurePosixPath


class SupportTier(enum.StrEnum):
    """Language analysis capability tier per CODEMIND AI specification."""

    FULL = "FULL"
    PARTIAL = "PARTIAL"
    DETECTED_ONLY = "DETECTED_ONLY"
    UNSUPPORTED = "UNSUPPORTED"


_EXTENSION_MAP: dict[str, tuple[str, SupportTier]] = {
    # Initial fully supported analysis targets (Phase 2-4)
    ".py": ("Python", SupportTier.FULL),
    ".pyi": ("Python", SupportTier.FULL),
    ".ts": ("TypeScript", SupportTier.FULL),
    ".tsx": ("TypeScript", SupportTier.FULL),
    ".mts": ("TypeScript", SupportTier.FULL),
    ".cts": ("TypeScript", SupportTier.FULL),
    ".js": ("JavaScript", SupportTier.FULL),
    ".jsx": ("JavaScript", SupportTier.FULL),
    ".mjs": ("JavaScript", SupportTier.FULL),
    ".cjs": ("JavaScript", SupportTier.FULL),
    # Partially supported (schemas, configs, docs)
    ".sql": ("SQL", SupportTier.PARTIAL),
    ".prisma": ("Prisma", SupportTier.PARTIAL),
    ".json": ("JSON", SupportTier.PARTIAL),
    ".yaml": ("YAML", SupportTier.PARTIAL),
    ".yml": ("YAML", SupportTier.PARTIAL),
    ".toml": ("TOML", SupportTier.PARTIAL),
    ".md": ("Markdown", SupportTier.PARTIAL),
    ".html": ("HTML", SupportTier.PARTIAL),
    ".css": ("CSS", SupportTier.PARTIAL),
    ".scss": ("CSS", SupportTier.PARTIAL),
    ".sh": ("Shell", SupportTier.PARTIAL),
    # Extensible future targets (detected only; never claimed as analyzed)
    ".java": ("Java", SupportTier.DETECTED_ONLY),
    ".go": ("Go", SupportTier.DETECTED_ONLY),
    ".php": ("PHP", SupportTier.DETECTED_ONLY),
    ".c": ("C", SupportTier.DETECTED_ONLY),
    ".h": ("C", SupportTier.DETECTED_ONLY),
    ".cpp": ("C++", SupportTier.DETECTED_ONLY),
    ".cc": ("C++", SupportTier.DETECTED_ONLY),
    ".hpp": ("C++", SupportTier.DETECTED_ONLY),
    ".cs": ("C#", SupportTier.DETECTED_ONLY),
    ".rs": ("Rust", SupportTier.DETECTED_ONLY),
    ".sol": ("Solidity", SupportTier.DETECTED_ONLY),
    ".kt": ("Kotlin", SupportTier.DETECTED_ONLY),
    ".kts": ("Kotlin", SupportTier.DETECTED_ONLY),
}

_FILENAME_MAP: dict[str, tuple[str, SupportTier]] = {
    "dockerfile": ("Docker", SupportTier.PARTIAL),
    "makefile": ("Make", SupportTier.PARTIAL),
}


def detect_language(relative_path: str) -> tuple[str | None, SupportTier]:
    """Identify language name and support tier from a normalized repository relative path."""
    posix = PurePosixPath(relative_path)
    name_lower = posix.name.lower()
    if name_lower in _FILENAME_MAP:
        return _FILENAME_MAP[name_lower]
    if name_lower.startswith("dockerfile."):
        return ("Docker", SupportTier.PARTIAL)

    suffix = posix.suffix.lower()
    if suffix in _EXTENSION_MAP:
        return _EXTENSION_MAP[suffix]
    return (None, SupportTier.UNSUPPORTED)
