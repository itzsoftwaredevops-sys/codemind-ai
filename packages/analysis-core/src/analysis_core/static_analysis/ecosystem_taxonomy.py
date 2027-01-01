"""Canonical dependency ecosystem taxonomy and alias normalization."""

from __future__ import annotations

from dataclasses import dataclass

# Canonical ecosystem names aligned with OSV/PURL conventions.
CANONICAL_ECOSYSTEM_TO_PURL: dict[str, str] = {
    "PyPI": "pypi",
    "npm": "npm",
    "Go": "golang",
    "Cargo": "cargo",
    "Maven": "maven",
    "RubyGems": "gem",
    "Packagist": "composer",
    "NuGet": "nuget",
}

ECOSYSTEM_ALIASES: dict[str, str] = {
    "pypi": "PyPI",
    "python": "PyPI",
    "py": "PyPI",
    "pip": "PyPI",
    "poetry": "PyPI",
    "uv": "PyPI",
    "npm": "npm",
    "javascript": "npm",
    "js": "npm",
    "typescript": "npm",
    "ts": "npm",
    "node": "npm",
    "nodejs": "npm",
    "pnpm": "npm",
    "yarn": "npm",
    "go": "Go",
    "golang": "Go",
    "gomod": "Go",
    "cargo": "Cargo",
    "rust": "Cargo",
    "crates": "Cargo",
    "maven": "Maven",
    "java": "Maven",
    "rubygems": "RubyGems",
    "ruby": "RubyGems",
    "gem": "RubyGems",
    "packagist": "Packagist",
    "php": "Packagist",
    "composer": "Packagist",
    "nuget": "NuGet",
    "dotnet": "NuGet",
    "csharp": "NuGet",
}


@dataclass(frozen=True)
class NormalizedEcosystem:
    """Normalized ecosystem descriptor preserving the original raw identifier."""

    canonical: str
    original: str
    purl_type: str | None
    is_known: bool


def normalize_ecosystem(raw: str) -> NormalizedEcosystem:
    """Map an ecosystem alias to its canonical taxonomy identifier while keeping raw value."""
    original = raw
    cleaned = raw.strip()
    lowered = cleaned.lower()
    canonical = ECOSYSTEM_ALIASES.get(lowered)
    if canonical is not None:
        return NormalizedEcosystem(
            canonical=canonical,
            original=original,
            purl_type=CANONICAL_ECOSYSTEM_TO_PURL[canonical],
            is_known=True,
        )
    return NormalizedEcosystem(
        canonical=cleaned or "unknown",
        original=original,
        purl_type=None,
        is_known=False,
    )


def canonical_dependency_key(ecosystem: str, name: str) -> tuple[str, str]:
    """Return a collision-safe (canonical_ecosystem, normalized_package_name) comparison key."""
    norm_eco = normalize_ecosystem(ecosystem)
    norm_name = name.strip().lower()
    if norm_eco.canonical == "PyPI":
        norm_name = norm_name.replace("-", "_").replace(".", "_")
    return (norm_eco.canonical, norm_name)
