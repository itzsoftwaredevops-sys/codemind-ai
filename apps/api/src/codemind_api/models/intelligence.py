"""Phase 5 ORM models: api_endpoints, database_entities, database_relationships, docs."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from codemind_api.models.base import Base, UUIDPrimaryKeyMixin, utc_now


class ApiEndpoint(UUIDPrimaryKeyMixin, Base):
    """Extracted HTTP route and handler metadata."""

    __tablename__ = "api_endpoints"

    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    http_method: Mapped[str] = mapped_column(String(16), nullable=False)
    route_path: Mapped[str] = mapped_column(String(512), index=True, nullable=False)
    handler_name: Mapped[str] = mapped_column(String(200), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    line_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    request_schema: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    response_schema: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    auth_detected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=0.9, nullable=False)
    extraction_source: Mapped[str] = mapped_column(String(32), default="PYTHON_AST", nullable=False)


class DatabaseEntity(UUIDPrimaryKeyMixin, Base):
    """Extracted database table or ORM model entity."""

    __tablename__ = "database_entities"

    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    table_name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    orm_source: Mapped[str] = mapped_column(String(32), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    fields: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    indexes: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)


class DatabaseRelationship(UUIDPrimaryKeyMixin, Base):
    """Declared or inferred entity relationship between database tables."""

    __tablename__ = "database_relationships"

    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    source_entity_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("database_entities.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    target_entity_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("database_entities.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    relationship_type: Mapped[str] = mapped_column(String(32), nullable=False)
    is_declared: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    evidence_detail: Mapped[str] = mapped_column(Text, default="", nullable=False)


class DocumentationRecord(UUIDPrimaryKeyMixin, Base):
    """Generated OpenAPI or Markdown API documentation artifact."""

    __tablename__ = "documentation_records"

    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    doc_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    content: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
