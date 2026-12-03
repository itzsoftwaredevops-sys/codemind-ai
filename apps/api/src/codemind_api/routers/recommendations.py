"""Phase 7 REST API routes for refactoring, testing gaps, change impact, and roadmaps."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Query, Request

from codemind_api.core.dependencies import CurrentUser, DbSession
from codemind_api.schemas.common import ok
from codemind_api.schemas.recommendations import ChangeImpactRequest
from codemind_api.services.recommendations_service import (
    compute_change_impact,
    get_modernization_roadmap,
    get_refactoring_recommendations,
    get_testing_recommendations,
)

router = APIRouter(tags=["recommendations"])


@router.get("/analysis-runs/{run_id}/recommendations/refactoring")
def get_refactoring_recommendations_route(
    run_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
    category: str | None = Query(default=None),
) -> dict[str, object]:
    """List prioritized evidence-backed refactoring suggestions."""
    data = get_refactoring_recommendations(
        db=db,
        user=current_user,
        run_id=run_id,
        category=category,
    )
    return ok(request, data.model_dump(mode="json"))


@router.get("/analysis-runs/{run_id}/recommendations/testing")
def get_testing_recommendations_route(
    run_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """List testing gap recommendations and unit test starter scaffolds."""
    data = get_testing_recommendations(db=db, user=current_user, run_id=run_id)
    return ok(request, data.model_dump(mode="json"))


@router.post("/analysis-runs/{run_id}/change-impact")
def compute_change_impact_route(
    run_id: uuid.UUID,
    payload: ChangeImpactRequest,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Evaluate downstream blast radius for a modified repository file or symbol."""
    data = compute_change_impact(db=db, user=current_user, run_id=run_id, payload=payload)
    return ok(request, data.model_dump(mode="json"))


@router.get("/analysis-runs/{run_id}/recommendations/roadmap")
def get_modernization_roadmap_route(
    run_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Return sequenced 4-wave modernization roadmap with effort estimate bounds."""
    data = get_modernization_roadmap(db=db, user=current_user, run_id=run_id)
    return ok(request, data.model_dump(mode="json"))
