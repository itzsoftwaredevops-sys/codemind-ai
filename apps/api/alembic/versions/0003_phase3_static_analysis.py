"""Phase 3: architecture_nodes, architecture_edges, dependencies, and quality_metrics.

Revision ID: 0003_phase3
Revises: 0002_phase2
Create Date: 2026-12-03
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_phase3"
down_revision: str | Sequence[str] | None = "0002_phase2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "architecture_nodes",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "analysis_run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "file_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("repository_files.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("node_type", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("qualified_name", sa.String(length=1024), nullable=False),
        sa.Column("layer", sa.String(length=32), nullable=False),
        sa.Column(
            "evidence_source", sa.String(length=32), nullable=False, server_default="AST"
        ),
        sa.Column("metadata", sa.JSON(), nullable=False),
    )
    op.create_index(
        "ix_architecture_nodes_analysis_run_id",
        "architecture_nodes",
        ["analysis_run_id"],
        unique=False,
    )
    op.create_index(
        "ix_architecture_nodes_node_type", "architecture_nodes", ["node_type"], unique=False
    )

    op.create_table(
        "architecture_edges",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "analysis_run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "source_node_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("architecture_nodes.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "target_node_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("architecture_nodes.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("edge_type", sa.String(length=32), nullable=False),
        sa.Column("evidence_file", sa.String(length=1024), nullable=False),
        sa.Column("evidence_line", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("is_inferred", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
    )
    op.create_index(
        "ix_architecture_edges_analysis_run_id",
        "architecture_edges",
        ["analysis_run_id"],
        unique=False,
    )
    op.create_index(
        "ix_architecture_edges_source_node_id",
        "architecture_edges",
        ["source_node_id"],
        unique=False,
    )
    op.create_index(
        "ix_architecture_edges_target_node_id",
        "architecture_edges",
        ["target_node_id"],
        unique=False,
    )

    op.create_table(
        "dependencies",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "analysis_run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("ecosystem", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("version_spec", sa.String(length=120), nullable=False, server_default="*"),
        sa.Column("resolved_version", sa.String(length=120), nullable=True),
        sa.Column(
            "dependency_type", sa.String(length=24), nullable=False, server_default="DIRECT"
        ),
        sa.Column("manifest_path", sa.String(length=1024), nullable=False),
        sa.Column("is_outdated", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_unused_candidate", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index(
        "ix_dependencies_analysis_run_id", "dependencies", ["analysis_run_id"], unique=False
    )
    op.create_index("ix_dependencies_name", "dependencies", ["name"], unique=False)

    op.create_table(
        "quality_metrics",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "analysis_run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "file_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("repository_files.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("scope", sa.String(length=24), nullable=False),
        sa.Column("symbol_name", sa.String(length=256), nullable=True),
        sa.Column("loc", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("cyclomatic_complexity", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("max_nesting", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("duplication_pct", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("maintainability_score", sa.Float(), nullable=False, server_default="100.0"),
        sa.Column(
            "metric_kind", sa.String(length=24), nullable=False, server_default="MEASURED"
        ),
        sa.Column("details", sa.JSON(), nullable=False),
    )
    op.create_index(
        "ix_quality_metrics_analysis_run_id",
        "quality_metrics",
        ["analysis_run_id"],
        unique=False,
    )
    op.create_index("ix_quality_metrics_scope", "quality_metrics", ["scope"], unique=False)


def downgrade() -> None:
    op.drop_table("quality_metrics")
    op.drop_table("dependencies")
    op.drop_table("architecture_edges")
    op.drop_table("architecture_nodes")
