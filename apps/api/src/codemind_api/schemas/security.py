"""Pydantic schemas for Phase 4 security findings, scanner coverage, and technical debt."""

from __future__ import annotations

import uuid
from datetime import datetime

from analysis_core.security.models import VerificationStatus
from pydantic import BaseModel, ConfigDict


class ScannerCoverageOut(BaseModel):
    """Per-scanner execution and availability coverage."""

    scanner: str
    available: bool
    status: str
    findings_count: int
    detail: str


class SecurityFindingOut(BaseModel):
    """Normalized security finding returned to authorized users."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_run_id: uuid.UUID
    rule_id: str
    title: str
    severity: str
    confidence: str
    category: str
    file_path: str
    start_line: int
    end_line: int
    evidence_snippet_redacted: str
    detection_source: str
    explanation: str
    remediation: str
    verification_status: str
    reviewed_by: uuid.UUID | None
    fingerprint: str
    created_at: datetime


class SecurityFindingStatusUpdate(BaseModel):
    """Update verification/triage status on a security finding."""

    verification_status: VerificationStatus


class SecurityPayloadOut(BaseModel):
    """Complete security intelligence payload including explicit scanner coverage."""

    analysis_run_id: uuid.UUID
    scanners: list[ScannerCoverageOut]
    severity_counts: dict[str, int]
    findings: list[SecurityFindingOut]


class TechnicalDebtItemOut(BaseModel):
    """Prioritized technical debt register item (effort explicitly marked as estimate)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_run_id: uuid.UUID
    category: str
    title: str
    priority_score: int
    risk_level: str
    file_path: str | None
    evidence_ref: str
    remediation_summary: str
    estimated_effort_min_hrs: float
    estimated_effort_max_hrs: float
    is_estimate: bool


class TechnicalDebtPayloadOut(BaseModel):
    """Technical debt register payload for an analysis run."""

    analysis_run_id: uuid.UUID
    total_estimated_min_hrs: float
    total_estimated_max_hrs: float
    items: list[TechnicalDebtItemOut]
