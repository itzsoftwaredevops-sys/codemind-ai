"""Phase 5: api_endpoints, database_entities, database_relationships, and documentation_records.

Revision ID: 0005_phase5
Revises: 0004_phase4
Create Date: 2026-12-03
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_phase5"
down_revision: str | Sequence[str] | None = "0004_phase4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "api_endpoints",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "analysis_run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("http_method", sa.String(length=16), nullable=False),
        sa.Column("route_path", sa.String(length=512), nullable=False),
        sa.Column("handler_name", sa.String(length=200), nullable=False),
        sa.Column("file_path", sa.String(length=1024), nullable=False),
        sa.Column("line_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("request_schema", sa.JSON(), nullable=False),
        sa.Column("response_schema", sa.JSON(), nullable=False),
        sa.Column("auth_detected", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0.9"),
        sa.Column(
            "extraction_source", sa.String(length=32), nullable=False, server_default="PYTHON_AST"
        ),
    )
    op.create_index(
        "ix_api_endpoints_analysis_run_id", "api_endpoints", ["analysis_run_id"], unique=False
    )
    op.create_index("ix_api_endpoints_route_path", "api_endpoints", ["route_path"], unique=False)

    op.create_table(
        "database_entities",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "analysis_run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("table_name", sa.String(length=200), nullable=False),
        sa.Column("orm_source", sa.String(length=32), nullable=False),
        sa.Column("file_path", sa.String(length=1024), nullable=False),
        sa.Column("fields", sa.JSON(), nullable=False),
        sa.Column("indexes", sa.JSON(), nullable=False),
    )
    op.create_index(
        "ix_database_entities_analysis_run_id",
        "database_entities",
        ["analysis_run_id"],
        unique=False,
    )
    op.create_index(
        "ix_database_entities_table_name", "database_entities", ["table_name"], unique=False
    )

    op.create_table(
        "database_relationships",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "analysis_run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "source_entity_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("database_entities.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "target_entity_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("database_entities.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("relationship_type", sa.String(length=32), nullable=False),
        sa.Column("is_declared", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("evidence_detail", sa.Text(), nullable=False, server_default=""),
    )
    op.create_index(
        "ix_database_relationships_analysis_run_id",
        "database_relationships",
        ["analysis_run_id"],
        unique=False,
    )
    op.create_index(
        "ix_database_relationships_source_entity_id",
        "database_relationships",
        ["source_entity_id"],
        unique=False,
    )
    op.create_index(
        "ix_database_relationships_target_entity_id",
        "database_relationships",
        ["target_entity_id"],
        unique=False,
    )

    op.create_table(
        "documentation_records",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "analysis_run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("doc_type", sa.String(length=32), nullable=False),
        sa.Column("content", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_documentation_records_analysis_run_id",
        "documentation_records",
        ["analysis_run_id"],
        unique=False,
    )
    op.create_index(
        "ix_documentation_records_doc_type",
        "documentation_records",
        ["doc_type"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("documentation_records")
    op.drop_table("database_relationships")
    op.drop_table("database_entities")
    op.drop_table("api_endpoints")
