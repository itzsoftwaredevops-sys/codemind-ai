"""Normalized security finding, scanner coverage, and technical debt contracts."""

from __future__ import annotations

import enum
import hashlib
from dataclasses import dataclass, field


class FindingSeverity(enum.StrEnum):
    """Normalized finding severity levels."""

    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFORMATIONAL = "INFORMATIONAL"


class FindingConfidence(enum.StrEnum):
    """Normalized finding confidence levels."""

    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class DetectionSource(enum.StrEnum):
    """Originating security detection tool or rule engine."""

    SEMGREP = "SEMGREP"
    OSV_SCANNER = "OSV_SCANNER"
    CUSTOM_RULE = "CUSTOM_RULE"


class VerificationStatus(enum.StrEnum):
    """Developer triage status for security findings."""

    OPEN = "OPEN"
    FALSE_POSITIVE = "FALSE_POSITIVE"
    DISMISSED = "DISMISSED"
    RESOLVED = "RESOLVED"


@dataclass(frozen=True)
class NormalizedSecurityFinding:
    """Unified security finding produced by Semgrep, OSV-Scanner, or custom static rules."""

    rule_id: str
    title: str
    severity: FindingSeverity
    confidence: FindingConfidence
    category: str
    file_path: str
    start_line: int
    end_line: int
    evidence_snippet_redacted: str
    detection_source: DetectionSource
    explanation: str
    remediation: str
    fingerprint: str
    vulnerable_package: str | None = None


@dataclass(frozen=True)
class ScannerCoverageStatus:
    """Explicit scan coverage record (never hides unavailable tools or errors)."""

    scanner: str
    available: bool
    status: str
    findings_count: int
    detail: str


@dataclass(frozen=True)
class TechnicalDebtRecord:
    """Prioritized technical debt item with explicit effort estimate range."""

    category: str
    title: str
    priority_score: int
    risk_level: str
    file_path: str | None
    evidence_ref: str
    remediation_summary: str
    estimated_effort_min_hrs: float
    estimated_effort_max_hrs: float
    is_estimate: bool = True


@dataclass
class SecurityAndDebtResult:
    """Complete Phase 4 security scan and technical debt output."""

    findings: list[NormalizedSecurityFinding] = field(default_factory=list)
    coverage: list[ScannerCoverageStatus] = field(default_factory=list)
    vulnerable_packages: set[str] = field(default_factory=set)
    debt_items: list[TechnicalDebtRecord] = field(default_factory=list)


def compute_finding_fingerprint(
    *,
    detection_source: str,
    rule_id: str,
    file_path: str,
    start_line: int,
) -> str:
    """Create a stable fingerprint for deduplication and commit-to-commit comparison."""
    raw = f"{detection_source}:{rule_id}:{file_path}:{start_line}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]
