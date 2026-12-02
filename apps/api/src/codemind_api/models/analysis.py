"""Phase 3 static analysis ORM models: architecture nodes/edges, dependencies, quality metrics."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from codemind_api.models.base import Base, UUIDPrimaryKeyMixin


class ArchitectureNode(UUIDPrimaryKeyMixin, Base):
    """Architectural module, service, controller, route, model, or component node."""

    __tablename__ = "architecture_nodes"

    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    file_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("repository_files.id", ondelete="SET NULL"),
        nullable=True,
    )
    node_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    qualified_name: Mapped[str] = mapped_column(String(1024), nullable=False)
    layer: Mapped[str] = mapped_column(String(32), nullable=False)
    evidence_source: Mapped[str] = mapped_column(String(32), default="AST", nullable=False)
    node_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSON, default=dict, nullable=False
    )


class ArchitectureEdge(UUIDPrimaryKeyMixin, Base):
    """Directed architectural relationship backed by source evidence."""

    __tablename__ = "architecture_edges"

    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    source_node_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("architecture_nodes.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    target_node_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("architecture_nodes.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    edge_type: Mapped[str] = mapped_column(String(32), nullable=False)
    evidence_file: Mapped[str] = mapped_column(String(1024), nullable=False)
    evidence_line: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_inferred: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)


class DependencyRecord(UUIDPrimaryKeyMixin, Base):
    """External package dependency declared in a repository manifest."""

    __tablename__ = "dependencies"

    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    ecosystem: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    version_spec: Mapped[str] = mapped_column(String(120), default="*", nullable=False)
    resolved_version: Mapped[str | None] = mapped_column(String(120), nullable=True)
    dependency_type: Mapped[str] = mapped_column(String(24), default="DIRECT", nullable=False)
    manifest_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    is_outdated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_unused_candidate: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class QualityMetric(UUIDPrimaryKeyMixin, Base):
    """Measured or heuristic code quality metric at REPO, FILE, or FUNCTION scope."""

    __tablename__ = "quality_metrics"

    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    file_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("repository_files.id", ondelete="SET NULL"),
        nullable=True,
    )
    scope: Mapped[str] = mapped_column(String(24), index=True, nullable=False)
    symbol_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    loc: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cyclomatic_complexity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    max_nesting: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duplication_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    maintainability_score: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    metric_kind: Mapped[str] = mapped_column(String(24), default="MEASURED", nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
