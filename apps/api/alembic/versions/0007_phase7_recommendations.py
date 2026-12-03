"""Phase 7: refactoring_recommendations and test_recommendations tables.

Revision ID: 0007_phase7
Revises: 0006_phase6
Create Date: 2026-12-03
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007_phase7"
down_revision: str | Sequence[str] | None = "0006_phase6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "refactoring_recommendations",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "analysis_run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("category", sa.String(length=48), nullable=False),
        sa.Column("file_path", sa.String(length=1024), nullable=False),
        sa.Column("start_line", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("end_line", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("problem_statement", sa.Text(), nullable=False),
        sa.Column("evidence", sa.Text(), nullable=False),
        sa.Column("proposed_change", sa.Text(), nullable=False),
        sa.Column("expected_benefit", sa.Text(), nullable=False),
        sa.Column("risks", sa.Text(), nullable=False, server_default=""),
        sa.Column("priority_score", sa.Integer(), nullable=False, server_default="50"),
        sa.Column("is_ai_generated", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index(
        "ix_refactoring_recommendations_analysis_run_id",
        "refactoring_recommendations",
        ["analysis_run_id"],
        unique=False,
    )
    op.create_index(
        "ix_refactoring_recommendations_category",
        "refactoring_recommendations",
        ["category"],
        unique=False,
    )
    op.create_index(
        "ix_refactoring_recommendations_priority_score",
        "refactoring_recommendations",
        ["priority_score"],
        unique=False,
    )

    op.create_table(
        "test_recommendations",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "analysis_run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("target_file", sa.String(length=1024), nullable=False),
        sa.Column("target_symbol", sa.String(length=256), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("suggested_cases", sa.JSON(), nullable=False),
        sa.Column("scaffold_code", sa.Text(), nullable=False, server_default=""),
        sa.Column("priority_score", sa.Integer(), nullable=False, server_default="50"),
        sa.Column("is_ai_generated", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index(
        "ix_test_recommendations_analysis_run_id",
        "test_recommendations",
        ["analysis_run_id"],
        unique=False,
    )
    op.create_index(
        "ix_test_recommendations_priority_score",
        "test_recommendations",
        ["priority_score"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_test_recommendations_priority_score", table_name="test_recommendations")
    op.drop_index("ix_test_recommendations_analysis_run_id", table_name="test_recommendations")
    op.drop_table("test_recommendations")
    op.drop_index(
        "ix_refactoring_recommendations_priority_score",
        table_name="refactoring_recommendations",
    )
    op.drop_index(
        "ix_refactoring_recommendations_category",
        table_name="refactoring_recommendations",
    )
    op.drop_index(
        "ix_refactoring_recommendations_analysis_run_id",
        table_name="refactoring_recommendations",
    )
    op.drop_table("refactoring_recommendations")
