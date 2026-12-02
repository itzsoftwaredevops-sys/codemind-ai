"""Static analysis endpoints for dependency intelligence and code quality metrics."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Request

from codemind_api.core.dependencies import CurrentUser, DbSession
from codemind_api.schemas.common import ok
from codemind_api.services.analysis_service import get_run_dependencies, get_run_quality

router = APIRouter(tags=["analysis"])


@router.get("/analysis-runs/{run_id}/dependencies")
def get_dependencies_route(
    run_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Return declared dependencies, internal graph nodes/edges, cycles, and coupling."""
    payload = get_run_dependencies(db=db, user=current_user, run_id=run_id)
    return ok(request, payload.model_dump(mode="json"))


@router.get("/analysis-runs/{run_id}/quality")
def get_quality_route(
    run_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Return measured complexity/LOC metrics, heuristic maintainability, and duplications."""
    payload = get_run_quality(db=db, user=current_user, run_id=run_id)
    return ok(request, payload.model_dump(mode="json"))
