"""Query service for Phase 5 architecture, API intelligence, and database schemas."""

from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi import status
from sqlalchemy.orm import Session

from codemind_api.core.dependencies import get_workspace_access
from codemind_api.core.exceptions import AppError
from codemind_api.models import (
    AnalysisRun,
    ApiEndpoint,
    ArchitectureEdge,
    ArchitectureNode,
    DatabaseEntity,
    DatabaseRelationship,
    DocumentationRecord,
    User,
    WorkspaceRole,
)
from codemind_api.schemas.analysis import ArchitectureEdgeOut, ArchitectureNodeOut
from codemind_api.schemas.intelligence import (
    ApiEndpointOut,
    ApiEndpointsPayloadOut,
    ArchitecturePayloadOut,
    DatabaseEntityOut,
    DatabaseRelationshipOut,
    DatabaseSchemaPayloadOut,
)


def _get_authorized_run(
    *,
    db: Session,
    user: User,
    run_id: uuid.UUID,
) -> AnalysisRun:
    run = db.get(AnalysisRun, run_id)
    if run is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="ANALYSIS_RUN_NOT_FOUND",
            message="Analysis run not found.",
        )
    get_workspace_access(
        db=db,
        user=user,
        workspace_id=run.workspace_id,
        min_role=WorkspaceRole.VIEWER.value,
    )
    return run


def get_run_architecture(
    *,
    db: Session,
    user: User,
    run_id: uuid.UUID,
    node_type: str | None = None,
    layer: str | None = None,
) -> ArchitecturePayloadOut:
    """Return persisted architecture graph nodes and edges with layer summaries."""
    run = _get_authorized_run(db=db, user=user, run_id=run_id)
    all_nodes = (
        db.query(ArchitectureNode)
        .filter(ArchitectureNode.analysis_run_id == run.id)
        .order_by(ArchitectureNode.qualified_name.asc())
        .all()
    )
    layer_counts: dict[str, int] = {}
    node_type_counts: dict[str, int] = {}
    for n in all_nodes:
        layer_counts[n.layer] = layer_counts.get(n.layer, 0) + 1
        node_type_counts[n.node_type] = node_type_counts.get(n.node_type, 0) + 1

    filtered_nodes = [
        n
        for n in all_nodes
        if (not node_type or n.node_type == node_type.strip().upper())
        and (not layer or n.layer == layer.strip().upper())
    ]
    visible_ids = {n.id for n in filtered_nodes}

    all_edges = (
        db.query(ArchitectureEdge)
        .filter(ArchitectureEdge.analysis_run_id == run.id)
        .order_by(ArchitectureEdge.evidence_file.asc(), ArchitectureEdge.evidence_line.asc())
        .all()
    )
    filtered_edges = [
        e
        for e in all_edges
        if e.source_node_id in visible_ids and e.target_node_id in visible_ids
    ]

    return ArchitecturePayloadOut(
        analysis_run_id=run.id,
        layer_counts=layer_counts,
        node_type_counts=node_type_counts,
        nodes=[ArchitectureNodeOut.model_validate(n) for n in filtered_nodes],
        edges=[ArchitectureEdgeOut.model_validate(e) for e in filtered_edges],
    )


def get_run_api_endpoints(
    *,
    db: Session,
    user: User,
    run_id: uuid.UUID,
) -> ApiEndpointsPayloadOut:
    """Return extracted API endpoints plus generated OpenAPI JSON and Markdown docs."""
    run = _get_authorized_run(db=db, user=user, run_id=run_id)
    endpoints = (
        db.query(ApiEndpoint)
        .filter(ApiEndpoint.analysis_run_id == run.id)
        .order_by(ApiEndpoint.route_path.asc(), ApiEndpoint.http_method.asc())
        .all()
    )
    docs = (
        db.query(DocumentationRecord)
        .filter(DocumentationRecord.analysis_run_id == run.id)
        .all()
    )
    openapi_spec: dict[str, Any] | None = None
    markdown_docs: str | None = None
    for doc in docs:
        if doc.doc_type == "OPENAPI":
            try:
                parsed = json.loads(doc.content)
                if isinstance(parsed, dict):
                    openapi_spec = parsed
            except json.JSONDecodeError:
                openapi_spec = None
        elif doc.doc_type == "MARKDOWN_API":
            markdown_docs = doc.content

    return ApiEndpointsPayloadOut(
        analysis_run_id=run.id,
        endpoints=[ApiEndpointOut.model_validate(ep) for ep in endpoints],
        openapi_spec=openapi_spec,
        markdown_docs=markdown_docs,
    )


def get_run_database_schema(
    *,
    db: Session,
    user: User,
    run_id: uuid.UUID,
) -> DatabaseSchemaPayloadOut:
    """Return extracted database entities and declared vs. inferred relationships."""
    run = _get_authorized_run(db=db, user=user, run_id=run_id)
    entities = (
        db.query(DatabaseEntity)
        .filter(DatabaseEntity.analysis_run_id == run.id)
        .order_by(DatabaseEntity.table_name.asc())
        .all()
    )
    relationships = (
        db.query(DatabaseRelationship)
        .filter(DatabaseRelationship.analysis_run_id == run.id)
        .all()
    )
    declared_count = sum(1 for r in relationships if r.is_declared)
    inferred_count = sum(1 for r in relationships if not r.is_declared)

    return DatabaseSchemaPayloadOut(
        analysis_run_id=run.id,
        entities=[DatabaseEntityOut.model_validate(e) for e in entities],
        relationships=[DatabaseRelationshipOut.model_validate(r) for r in relationships],
        declared_count=declared_count,
        inferred_count=inferred_count,
    )
