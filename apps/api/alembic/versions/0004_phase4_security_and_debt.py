"""Phase 4: security_findings and technical_debt_items tables.

Revision ID: 0004_phase4
Revises: 0003_phase3
Create Date: 2026-12-03
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_phase4"
down_revision: str | Sequence[str] | None = "0003_phase3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "security_findings",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "analysis_run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("rule_id", sa.String(length=200), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("severity", sa.String(length=24), nullable=False),
        sa.Column("confidence", sa.String(length=24), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("file_path", sa.String(length=1024), nullable=False),
        sa.Column("start_line", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("end_line", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("evidence_snippet_redacted", sa.Text(), nullable=False, server_default=""),
        sa.Column("detection_source", sa.String(length=32), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False, server_default=""),
        sa.Column("remediation", sa.Text(), nullable=False, server_default=""),
        sa.Column(
            "verification_status", sa.String(length=24), nullable=False, server_default="OPEN"
        ),
        sa.Column(
            "reviewed_by",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("fingerprint", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_security_findings_analysis_run_id",
        "security_findings",
        ["analysis_run_id"],
        unique=False,
    )
    op.create_index(
        "ix_security_findings_severity", "security_findings", ["severity"], unique=False
    )
    op.create_index(
        "ix_security_findings_category", "security_findings", ["category"], unique=False
    )
    op.create_index(
        "ix_security_findings_detection_source",
        "security_findings",
        ["detection_source"],
        unique=False,
    )
    op.create_index(
        "ix_security_findings_verification_status",
        "security_findings",
        ["verification_status"],
        unique=False,
    )
    op.create_index(
        "ix_security_findings_fingerprint", "security_findings", ["fingerprint"], unique=False
    )

    op.create_table(
        "technical_debt_items",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "analysis_run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("category", sa.String(length=48), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("priority_score", sa.Integer(), nullable=False, server_default="50"),
        sa.Column("risk_level", sa.String(length=24), nullable=False),
        sa.Column("file_path", sa.String(length=1024), nullable=True),
        sa.Column("evidence_ref", sa.Text(), nullable=False, server_default=""),
        sa.Column("remediation_summary", sa.Text(), nullable=False, server_default=""),
        sa.Column(
            "estimated_effort_min_hrs", sa.Float(), nullable=False, server_default="0.5"
        ),
        sa.Column(
            "estimated_effort_max_hrs", sa.Float(), nullable=False, server_default="2.0"
        ),
        sa.Column("is_estimate", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_index(
        "ix_technical_debt_items_analysis_run_id",
        "technical_debt_items",
        ["analysis_run_id"],
        unique=False,
    )
    op.create_index(
        "ix_technical_debt_items_category", "technical_debt_items", ["category"], unique=False
    )
    op.create_index(
        "ix_technical_debt_items_priority_score",
        "technical_debt_items",
        ["priority_score"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("technical_debt_items")
    op.drop_table("security_findings")
