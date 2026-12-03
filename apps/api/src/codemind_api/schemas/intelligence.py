"""Pydantic schemas for Phase 5 architecture graphs, API intelligence, and DB schemas."""

from __future__ import annotations

import uuid
from typing import Any

from pydantic import BaseModel, ConfigDict

from codemind_api.schemas.analysis import ArchitectureEdgeOut, ArchitectureNodeOut


class ArchitecturePayloadOut(BaseModel):
    """Architecture graph payload with layer breakdown and traceable evidence."""

    analysis_run_id: uuid.UUID
    layer_counts: dict[str, int]
    node_type_counts: dict[str, int]
    nodes: list[ArchitectureNodeOut]
    edges: list[ArchitectureEdgeOut]


class ApiEndpointOut(BaseModel):
    """Extracted API endpoint summary."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    http_method: str
    route_path: str
    handler_name: str
    file_path: str
    line_number: int
    request_schema: dict[str, Any]
    response_schema: dict[str, Any]
    auth_detected: bool
    confidence: float
    extraction_source: str


class ApiEndpointsPayloadOut(BaseModel):
    """API intelligence payload with endpoints and generated docs availability."""

    analysis_run_id: uuid.UUID
    endpoints: list[ApiEndpointOut]
    openapi_spec: dict[str, Any] | None = None
    markdown_docs: str | None = None


class DatabaseEntityOut(BaseModel):
    """Extracted database entity/table."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    table_name: str
    orm_source: str
    file_path: str
    fields: list[dict[str, Any]]
    indexes: list[str]


class DatabaseRelationshipOut(BaseModel):
    """Entity relationship explicitly distinguishing declared vs. inferred edges."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_entity_id: uuid.UUID
    target_entity_id: uuid.UUID
    relationship_type: str
    is_declared: bool
    evidence_detail: str


class DatabaseSchemaPayloadOut(BaseModel):
    """Complete database schema and ER graph payload."""

    analysis_run_id: uuid.UUID
    entities: list[DatabaseEntityOut]
    relationships: list[DatabaseRelationshipOut]
    declared_count: int
    inferred_count: int
