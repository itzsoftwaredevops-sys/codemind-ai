"""Phase 8: reports table for persisted 13-section Web, Markdown, and PDF exports.

Revision ID: 0008_phase8
Revises: 0007_phase7
Create Date: 2026-12-03
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008_phase8"
down_revision: str | Sequence[str] | None = "0007_phase7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "reports",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "workspace_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "analysis_run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "generated_by",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("format", sa.String(length=24), nullable=False, server_default="WEB"),
        sa.Column("storage_ref", sa.Text(), nullable=True),
        sa.Column("summary_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_reports_workspace_id", "reports", ["workspace_id"], unique=False)
    op.create_index("ix_reports_analysis_run_id", "reports", ["analysis_run_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_reports_analysis_run_id", table_name="reports")
    op.drop_index("ix_reports_workspace_id", table_name="reports")
    op.drop_table("reports")
