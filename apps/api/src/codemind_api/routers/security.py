"""Security intelligence, finding triage, and technical debt register endpoints."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Request

from codemind_api.core.dependencies import CurrentUser, DbSession
from codemind_api.schemas.common import ok
from codemind_api.schemas.security import SecurityFindingStatusUpdate
from codemind_api.services.security_service import (
    get_run_security,
    get_run_technical_debt,
    update_security_finding_status,
)

router = APIRouter(tags=["security"])


@router.get("/analysis-runs/{run_id}/security")
def get_security_route(
    run_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
    severity: Annotated[str | None, Query()] = None,
    verification_status: Annotated[str | None, Query()] = None,
) -> dict[str, object]:
    """Return normalized security findings and explicit scanner coverage."""
    payload = get_run_security(
        db=db,
        user=current_user,
        run_id=run_id,
        severity_filter=severity,
        status_filter=verification_status,
    )
    return ok(request, payload.model_dump(mode="json"))


@router.patch("/security-findings/{finding_id}")
def update_finding_status_route(
    finding_id: uuid.UUID,
    payload: SecurityFindingStatusUpdate,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Update verification status of a finding (DEVELOPER+ required)."""
    updated = update_security_finding_status(
        db=db,
        user=current_user,
        finding_id=finding_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    return ok(request, updated.model_dump(mode="json"))


@router.get("/analysis-runs/{run_id}/technical-debt")
def get_technical_debt_route(
    run_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
    category: Annotated[str | None, Query()] = None,
) -> dict[str, object]:
    """Return prioritized technical debt register with estimated effort ranges."""
    payload = get_run_technical_debt(
        db=db,
        user=current_user,
        run_id=run_id,
        category_filter=category,
    )
    return ok(request, payload.model_dump(mode="json"))
