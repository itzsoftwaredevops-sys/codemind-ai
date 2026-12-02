"""Repository ingestion, branch/commit, file index, and analysis run ORM models."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from codemind_api.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, utc_now


class RepositorySourceType(enum.StrEnum):
    """Ingestion origin of a repository."""

    ZIP = "ZIP"
    GITHUB = "GITHUB"


class AnalysisRunStatus(enum.StrEnum):
    """Overall lifecycle status of an analysis run."""

    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    PARTIAL = "PARTIAL"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class AnalysisJobStage(enum.StrEnum):
    """Pipeline stage within an analysis run."""

    INGEST = "INGEST"
    PARSE = "PARSE"
    SECURITY = "SECURITY"
    API_DB = "API_DB"
    EMBED = "EMBED"
    REPORT = "REPORT"


class Repository(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Connected or uploaded software repository inside a project."""

    __tablename__ = "repositories"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    source_type: Mapped[str] = mapped_column(String(24), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    remote_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    default_branch: Mapped[str] = mapped_column(String(120), default="main", nullable=False)
    visibility: Mapped[str] = mapped_column(String(24), default="PRIVATE", nullable=False)
    storage_ref: Mapped[str | None] = mapped_column(String(500), nullable=True)

    branches: Mapped[list[RepositoryBranch]] = relationship(
        back_populates="repository",
        cascade="all, delete-orphan",
    )
    commits: Mapped[list[RepositoryCommit]] = relationship(
        back_populates="repository",
        cascade="all, delete-orphan",
    )
    analysis_runs: Mapped[list[AnalysisRun]] = relationship(
        back_populates="repository",
        cascade="all, delete-orphan",
    )


class RepositoryBranch(UUIDPrimaryKeyMixin, Base):
    """Tracked repository branch."""

    __tablename__ = "repository_branches"
    __table_args__ = (UniqueConstraint("repository_id", "name", name="uq_repo_branch"),)

    repository_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("repositories.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    head_commit_sha: Mapped[str | None] = mapped_column(String(64), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )

    repository: Mapped[Repository] = relationship(back_populates="branches")


class RepositoryCommit(UUIDPrimaryKeyMixin, Base):
    """Tracked repository commit snapshot."""

    __tablename__ = "repository_commits"
    __table_args__ = (UniqueConstraint("repository_id", "commit_sha", name="uq_repo_commit"),)

    repository_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("repositories.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    branch_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("repository_branches.id", ondelete="SET NULL"),
        nullable=True,
    )
    commit_sha: Mapped[str] = mapped_column(String(64), nullable=False)
    author_name: Mapped[str] = mapped_column(String(120), default="Unknown", nullable=False)
    message: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    committed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    repository: Mapped[Repository] = relationship(back_populates="commits")


class AnalysisRun(UUIDPrimaryKeyMixin, Base):
    """Execution snapshot of repository ingestion and analysis."""

    __tablename__ = "analysis_runs"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    repository_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("repositories.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    commit_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("repository_commits.id", ondelete="SET NULL"),
        nullable=True,
    )
    triggered_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(24),
        default=AnalysisRunStatus.QUEUED.value,
        index=True,
        nullable=False,
    )
    coverage_summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        index=True,
        nullable=False,
    )

    repository: Mapped[Repository] = relationship(back_populates="analysis_runs")
    jobs: Mapped[list[AnalysisJob]] = relationship(
        back_populates="analysis_run",
        cascade="all, delete-orphan",
    )
    files: Mapped[list[RepositoryFile]] = relationship(
        back_populates="analysis_run",
        cascade="all, delete-orphan",
    )
    detected_languages: Mapped[list[DetectedLanguage]] = relationship(
        back_populates="analysis_run",
        cascade="all, delete-orphan",
    )


class AnalysisJob(UUIDPrimaryKeyMixin, Base):
    """Per-stage background job progress record."""

    __tablename__ = "analysis_jobs"

    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    celery_task_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    stage: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="QUEUED", nullable=False)
    progress_pct: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    analysis_run: Mapped[AnalysisRun] = relationship(back_populates="jobs")


class RepositoryFile(UUIDPrimaryKeyMixin, Base):
    """Indexed repository file metadata (contents live in isolated storage)."""

    __tablename__ = "repository_files"

    repository_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("repositories.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    commit_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("repository_commits.id", ondelete="SET NULL"),
        nullable=True,
    )
    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    path: Mapped[str] = mapped_column(String(1024), index=True, nullable=False)
    extension: Mapped[str] = mapped_column(String(32), default="", nullable=False)
    language: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    support_tier: Mapped[str] = mapped_column(String(24), default="UNSUPPORTED", nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    line_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    is_binary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_ignored: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_manifest: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    analysis_run: Mapped[AnalysisRun] = relationship(back_populates="files")


class DetectedLanguage(UUIDPrimaryKeyMixin, Base):
    """Language and framework summary per analysis run."""

    __tablename__ = "detected_languages"

    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    language: Mapped[str] = mapped_column(String(64), nullable=False)
    support_tier: Mapped[str] = mapped_column(String(24), nullable=False)
    file_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    line_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    byte_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    frameworks: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    analysis_run: Mapped[AnalysisRun] = relationship(back_populates="detected_languages")
