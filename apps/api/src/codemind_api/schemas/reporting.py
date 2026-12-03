"""Pydantic schemas for Phase 8 reporting, snapshot comparison, and audit logs."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

ReportFormat = Literal["WEB", "MARKDOWN", "PDF"]


class ReportGenerateRequest(BaseModel):
    """Request payload to generate and persist a 13-section report snapshot."""

    format: ReportFormat = "WEB"


class ReportOut(BaseModel):
    """Persisted report artifact summary."""

    id: uuid.UUID
    workspace_id: uuid.UUID
    analysis_run_id: uuid.UUID
    generated_by: uuid.UUID | None = None
    format: str
    storage_ref: str | None = None
    health_verdict: str
    sections_count: int
    created_at: datetime


class ReportDetailOut(ReportOut):
    """Full 13-section assessment report payload for web viewing."""

    summary_json: dict[str, Any] = Field(default_factory=dict)


class SnapshotCompareOut(BaseModel):
    """Cross-commit / cross-run comparison diff summary."""

    base_run_id: str
    target_run_id: str
    verdict: str
    files_delta: dict[str, Any]
    metrics_delta: dict[str, Any]
    security_delta: dict[str, Any]
    dependencies_delta: dict[str, Any]


class AuditLogOut(BaseModel):
    """Audit trail event record."""

    id: uuid.UUID
    workspace_id: uuid.UUID | None = None
    actor_user_id: uuid.UUID | None = None
    action: str
    resource_type: str
    resource_id: str | None = None
    ip_address: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class AdminJobOut(BaseModel):
    """Background analysis job status entry for SUPER_ADMIN operations console."""

    id: uuid.UUID
    analysis_run_id: uuid.UUID
    stage: str
    status: str
    progress_pct: int
    attempts: int
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
