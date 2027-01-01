"""Static analysis engine modules for Phase 3."""

from analysis_core.static_analysis.ecosystem_taxonomy import (
    CANONICAL_ECOSYSTEM_TO_PURL,
    ECOSYSTEM_ALIASES,
    NormalizedEcosystem,
    canonical_dependency_key,
    normalize_ecosystem,
)

__all__ = [
    "CANONICAL_ECOSYSTEM_TO_PURL",
    "ECOSYSTEM_ALIASES",
    "NormalizedEcosystem",
    "canonical_dependency_key",
    "normalize_ecosystem",
]
