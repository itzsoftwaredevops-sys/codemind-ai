"""Authenticated user profile endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request

from codemind_api.core.dependencies import CurrentUser, DbSession
from codemind_api.schemas.common import ok
from codemind_api.schemas.user import UserOut, UserUpdateRequest
from codemind_api.services.audit_service import record_audit_event

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me")
def get_me(request: Request, current_user: CurrentUser) -> dict[str, object]:
    """Return the authenticated user's profile."""
    return ok(request, UserOut.model_validate(current_user).model_dump(mode="json"))


@router.patch("/me")
def update_me(
    payload: UserUpdateRequest,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Update editable fields on the authenticated user's profile."""
    current_user.full_name = payload.full_name.strip()
    record_audit_event(
        db,
        action="USER_PROFILE_UPDATED",
        resource_type="user",
        resource_id=str(current_user.id),
        actor_user_id=current_user.id,
        ip_address=request.client.host if request.client else None,
        details={"full_name": current_user.full_name},
    )
    db.commit()
    db.refresh(current_user)
    return ok(request, UserOut.model_validate(current_user).model_dump(mode="json"))
