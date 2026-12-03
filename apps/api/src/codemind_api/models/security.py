"""Phase 4 ORM models: security_findings and technical_debt_items."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from codemind_api.models.base import Base, UUIDPrimaryKeyMixin, utc_now


class SecurityFinding(UUIDPrimaryKeyMixin, Base):
    """Normalized security finding with redacted evidence and triage status."""

    __tablename__ = "security_findings"

    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    rule_id: Mapped[str] = mapped_column(String(200), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    severity: Mapped[str] = mapped_column(String(24), index=True, nullable=False)
    confidence: Mapped[str] = mapped_column(String(24), nullable=False)
    category: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    file_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    start_line: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    end_line: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    evidence_snippet_redacted: Mapped[str] = mapped_column(Text, default="", nullable=False)
    detection_source: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    remediation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    verification_status: Mapped[str] = mapped_column(
        String(24), default="OPEN", index=True, nullable=False
    )
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    fingerprint: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )


class TechnicalDebtItem(UUIDPrimaryKeyMixin, Base):
    """Prioritized technical debt register record with estimated effort ranges."""

    __tablename__ = "technical_debt_items"

    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    category: Mapped[str] = mapped_column(String(48), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    priority_score: Mapped[int] = mapped_column(Integer, default=50, index=True, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(24), nullable=False)
    file_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    evidence_ref: Mapped[str] = mapped_column(Text, default="", nullable=False)
    remediation_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    estimated_effort_min_hrs: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    estimated_effort_max_hrs: Mapped[float] = mapped_column(Float, default=2.0, nullable=False)
    is_estimate: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
