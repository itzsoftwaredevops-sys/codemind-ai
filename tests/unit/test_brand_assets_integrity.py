"""Byte-for-byte integrity checks for preserved CODEMIND AI brand assets and derived icons."""

from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUBLIC_DIR = ROOT / "apps" / "web" / "public"
BRAND_DIR = PUBLIC_DIR / "brand"
ORIGINALS_DIR = BRAND_DIR / "originals"

EXPECTED_ORIGINALS: dict[str, tuple[str, int, str]] = {
    "CODEMIND AI Icon.webp": (
        "icon.webp",
        29726,
        "ab601d4e9fdf3c79dd093920ed421427cae39e5395b9417203f31821119e809d",
    ),
    "CODEMIND AI Logo.webp": (
        "logo.webp",
        19006,
        "9ff953f1385cbcb7c3545c45d9fd43cd3c8dae2c4c45612c4031012d7f12985b",
    ),
    "CODEMIND AI Cover Banner.webp": (
        "cover-banner.webp",
        24950,
        "df603eb85f3afaf3eaf38894b87575f84599c26d97f05d9714a9d127e1a2bc49",
    ),
}

EXPECTED_DERIVED_FILES: dict[Path, bytes] = {
    BRAND_DIR / "icon-16.png": b"\x89PNG\r\n\x1a\n",
    BRAND_DIR / "icon-32.png": b"\x89PNG\r\n\x1a\n",
    BRAND_DIR / "icon-48.png": b"\x89PNG\r\n\x1a\n",
    BRAND_DIR / "icon-192.png": b"\x89PNG\r\n\x1a\n",
    BRAND_DIR / "apple-touch-icon.png": b"\x89PNG\r\n\x1a\n",
    PUBLIC_DIR / "favicon.ico": b"\x00\x00\x01\x00",
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_original_brand_assets_match_runtime_copies_byte_for_byte() -> None:
    """Every preserved original WebP must match its lowercase runtime copy and SHA-256."""
    for original_name, (runtime_name, expected_size, expected_sha) in EXPECTED_ORIGINALS.items():
        original_path = ORIGINALS_DIR / original_name
        runtime_path = BRAND_DIR / runtime_name

        assert original_path.is_file(), f"Missing original asset: {original_path}"
        assert runtime_path.is_file(), f"Missing runtime asset: {runtime_path}"

        orig_bytes = original_path.read_bytes()
        run_bytes = runtime_path.read_bytes()

        assert len(orig_bytes) == expected_size
        assert orig_bytes == run_bytes
        assert _sha256(original_path) == expected_sha
        assert _sha256(runtime_path) == expected_sha


def test_derived_platform_icons_exist_and_have_valid_headers() -> None:
    """Derived PNG icons and favicon.ico must exist, be non-empty, and carry valid magic bytes."""
    for icon_path, magic in EXPECTED_DERIVED_FILES.items():
        assert icon_path.is_file(), f"Missing derived icon: {icon_path}"
        data = icon_path.read_bytes()
        assert len(data) > 100
        assert data.startswith(magic), f"Invalid header for {icon_path}"
