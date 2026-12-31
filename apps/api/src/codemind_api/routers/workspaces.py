"""Workspace and member management endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Request, status

from codemind_api.core.dependencies import ActiveSettings, CurrentUser, DbSession
from codemind_api.schemas.common import ok
from codemind_api.schemas.workspace import (
    WorkspaceCreate,
    WorkspaceMemberAddRequest,
    WorkspaceMemberRoleUpdate,
    WorkspaceUpdate,
)
from codemind_api.services.workspace_service import (
    add_workspace_member,
    create_workspace,
    get_navigation_summary,
    get_workspace_detail,
    list_user_workspaces,
    list_workspace_members,
    remove_workspace_member,
    update_workspace,
    update_workspace_member_role,
)

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get("")
def list_workspaces(
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """List workspaces the current user is a member of."""
    items = list_user_workspaces(db=db, user=current_user)
    return ok(request, [item.model_dump(mode="json") for item in items])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_workspace_route(
    payload: WorkspaceCreate,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Create a new workspace owned by the authenticated user."""
    item = create_workspace(
        db=db,
        user=current_user,
        payload=payload,
        ip_address=_client_ip(request),
    )
    return ok(request, item.model_dump(mode="json"))


@router.get("/navigation-summary")
def navigation_summary_route(
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Return bounded authorized workspaces, recent projects, and recent analysis runs."""
    data = get_navigation_summary(db=db, user=current_user)
    return ok(request, data.model_dump(mode="json"))


@router.get("/{workspace_id}")
def get_workspace_route(
    workspace_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Fetch workspace details (member RBAC enforced)."""
    item = get_workspace_detail(db=db, user=current_user, workspace_id=workspace_id)
    return ok(request, item.model_dump(mode="json"))


@router.patch("/{workspace_id}")
def update_workspace_route(
    workspace_id: uuid.UUID,
    payload: WorkspaceUpdate,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Update workspace details (ADMIN+ required; AI policy requires WORKSPACE_OWNER)."""
    item = update_workspace(
        db=db,
        user=current_user,
        workspace_id=workspace_id,
        payload=payload,
        ip_address=_client_ip(request),
    )
    return ok(request, item.model_dump(mode="json"))


@router.get("/{workspace_id}/members")
def list_members_route(
    workspace_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """List members of a workspace."""
    items = list_workspace_members(db=db, user=current_user, workspace_id=workspace_id)
    return ok(request, [item.model_dump(mode="json") for item in items])


@router.post("/{workspace_id}/members", status_code=status.HTTP_201_CREATED)
def add_member_route(
    workspace_id: uuid.UUID,
    payload: WorkspaceMemberAddRequest,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
    settings: ActiveSettings,
) -> dict[str, object]:
    """Add an existing user to a workspace (ADMIN+ required)."""
    item = add_workspace_member(
        db=db,
        user=current_user,
        workspace_id=workspace_id,
        payload=payload,
        ip_address=_client_ip(request),
        settings=settings,
    )
    return ok(request, item.model_dump(mode="json"))


@router.patch("/{workspace_id}/members/{member_user_id}")
def update_member_role_route(
    workspace_id: uuid.UUID,
    member_user_id: uuid.UUID,
    payload: WorkspaceMemberRoleUpdate,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Update a workspace member's RBAC role (ADMIN+ required)."""
    item = update_workspace_member_role(
        db=db,
        user=current_user,
        workspace_id=workspace_id,
        member_user_id=member_user_id,
        payload=payload,
        ip_address=_client_ip(request),
    )
    return ok(request, item.model_dump(mode="json"))


@router.delete("/{workspace_id}/members/{member_user_id}")
def remove_member_route(
    workspace_id: uuid.UUID,
    member_user_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Remove a non-owner member from a workspace (ADMIN+ required)."""
    result = remove_workspace_member(
        db=db,
        user=current_user,
        workspace_id=workspace_id,
        member_user_id=member_user_id,
        ip_address=_client_ip(request),
    )
    return ok(request, result)
