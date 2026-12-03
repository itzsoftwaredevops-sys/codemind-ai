"""Phase 5 REST endpoints for architecture graph, API intelligence, and database schema."""

from __future__ import annotations

import json
import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Request, Response

from codemind_api.core.dependencies import CurrentUser, DbSession
from codemind_api.schemas.common import ok
from codemind_api.services.intelligence_service import (
    get_run_api_endpoints,
    get_run_architecture,
    get_run_database_schema,
)

router = APIRouter(tags=["intelligence"])


@router.get("/analysis-runs/{run_id}/architecture")
def get_architecture_route(
    run_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
    node_type: Annotated[str | None, Query()] = None,
    layer: Annotated[str | None, Query()] = None,
) -> dict[str, object]:
    """Return architecture graph nodes, edges, and layer summaries."""
    payload = get_run_architecture(
        db=db,
        user=current_user,
        run_id=run_id,
        node_type=node_type,
        layer=layer,
    )
    return ok(request, payload.model_dump(mode="json"))


@router.get("/analysis-runs/{run_id}/api-endpoints")
def get_api_endpoints_route(
    run_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Return extracted API endpoints with confidence scores and generated docs."""
    payload = get_run_api_endpoints(db=db, user=current_user, run_id=run_id)
    return ok(request, payload.model_dump(mode="json"))


@router.get("/analysis-runs/{run_id}/api-endpoints/export")
def export_api_docs_route(
    run_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
    format: Annotated[str, Query()] = "openapi",
) -> Response:
    """Download generated API documentation as OpenAPI JSON or Markdown."""
    payload = get_run_api_endpoints(db=db, user=current_user, run_id=run_id)
    fmt = format.strip().lower()
    if fmt == "markdown":
        content = payload.markdown_docs or "# No API endpoints discovered.\n"
        return Response(
            content=content,
            media_type="text/markdown",
            headers={
                "Content-Disposition": f'attachment; filename="api-docs-{run_id.hex[:8]}.md"'
            },
        )
    spec = payload.openapi_spec or {"openapi": "3.1.0", "paths": {}}
    return Response(
        content=json.dumps(spec, indent=2),
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="openapi-{run_id.hex[:8]}.json"'
        },
    )


@router.get("/analysis-runs/{run_id}/database-schema")
def get_database_schema_route(
    run_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Return extracted database entities and declared vs. inferred relationships."""
    payload = get_run_database_schema(db=db, user=current_user, run_id=run_id)
    return ok(request, payload.model_dump(mode="json"))
