"""Phase 2: repositories, branches, commits, analysis runs/jobs, indexed files, and languages.

Revision ID: 0002_phase2
Revises: 0001_phase1
Create Date: 2026-12-03
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_phase2"
down_revision: str | Sequence[str] | None = "0001_phase1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "repositories",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "workspace_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "project_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("source_type", sa.String(length=24), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("remote_url", sa.String(length=500), nullable=True),
        sa.Column(
            "default_branch",
            sa.String(length=120),
            nullable=False,
            server_default="main",
        ),
        sa.Column("visibility", sa.String(length=24), nullable=False, server_default="PRIVATE"),
        sa.Column("storage_ref", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_repositories_workspace_id", "repositories", ["workspace_id"], unique=False)
    op.create_index("ix_repositories_project_id", "repositories", ["project_id"], unique=False)

    op.create_table(
        "repository_branches",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "repository_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("repositories.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("head_commit_sha", sa.String(length=64), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("repository_id", "name", name="uq_repo_branch"),
    )
    op.create_index(
        "ix_repository_branches_repository_id",
        "repository_branches",
        ["repository_id"],
        unique=False,
    )

    op.create_table(
        "repository_commits",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "repository_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("repositories.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "branch_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("repository_branches.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("commit_sha", sa.String(length=64), nullable=False),
        sa.Column(
            "author_name",
            sa.String(length=120),
            nullable=False,
            server_default="Unknown",
        ),
        sa.Column("message", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("committed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("repository_id", "commit_sha", name="uq_repo_commit"),
    )
    op.create_index(
        "ix_repository_commits_repository_id",
        "repository_commits",
        ["repository_id"],
        unique=False,
    )

    op.create_table(
        "analysis_runs",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "workspace_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "project_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "repository_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("repositories.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "commit_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("repository_commits.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "triggered_by",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="QUEUED"),
        sa.Column("coverage_summary", sa.JSON(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_analysis_runs_workspace_id", "analysis_runs", ["workspace_id"], unique=False
    )
    op.create_index("ix_analysis_runs_project_id", "analysis_runs", ["project_id"], unique=False)
    op.create_index(
        "ix_analysis_runs_repository_id", "analysis_runs", ["repository_id"], unique=False
    )
    op.create_index("ix_analysis_runs_status", "analysis_runs", ["status"], unique=False)
    op.create_index("ix_analysis_runs_created_at", "analysis_runs", ["created_at"], unique=False)

    op.create_table(
        "analysis_jobs",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "analysis_run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("celery_task_id", sa.String(length=128), nullable=True),
        sa.Column("stage", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="QUEUED"),
        sa.Column("progress_pct", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ix_analysis_jobs_analysis_run_id", "analysis_jobs", ["analysis_run_id"], unique=False
    )

    op.create_table(
        "repository_files",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "repository_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("repositories.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "commit_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("repository_commits.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "analysis_run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("path", sa.String(length=1024), nullable=False),
        sa.Column("extension", sa.String(length=32), nullable=False, server_default=""),
        sa.Column("language", sa.String(length=64), nullable=True),
        sa.Column(
            "support_tier", sa.String(length=24), nullable=False, server_default="UNSUPPORTED"
        ),
        sa.Column("size_bytes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("line_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("is_binary", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_ignored", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_manifest", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index(
        "ix_repository_files_repository_id", "repository_files", ["repository_id"], unique=False
    )
    op.create_index(
        "ix_repository_files_analysis_run_id",
        "repository_files",
        ["analysis_run_id"],
        unique=False,
    )
    op.create_index("ix_repository_files_path", "repository_files", ["path"], unique=False)
    op.create_index(
        "ix_repository_files_language", "repository_files", ["language"], unique=False
    )

    op.create_table(
        "detected_languages",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "analysis_run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("language", sa.String(length=64), nullable=False),
        sa.Column("support_tier", sa.String(length=24), nullable=False),
        sa.Column("file_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("line_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("byte_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("frameworks", sa.JSON(), nullable=False),
    )
    op.create_index(
        "ix_detected_languages_analysis_run_id",
        "detected_languages",
        ["analysis_run_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("detected_languages")
    op.drop_table("repository_files")
    op.drop_table("analysis_jobs")
    op.drop_table("analysis_runs")
    op.drop_table("repository_commits")
    op.drop_table("repository_branches")
    op.drop_table("repositories")
