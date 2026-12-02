"""Project management and project audit history endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Query, Request, status

from codemind_api.core.dependencies import CurrentUser, DbSession
from codemind_api.schemas.common import ok
from codemind_api.schemas.project import ProjectCreate, ProjectUpdate
from codemind_api.services.project_service import (
    create_project,
    delete_project,
    get_project_detail,
    get_project_history,
    list_workspace_projects,
    update_project,
)

router = APIRouter(tags=["projects"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get("/workspaces/{workspace_id}/projects")
def list_projects_route(
    workspace_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
    include_archived: bool = Query(default=True),
) -> dict[str, object]:
    """List projects in a workspace."""
    items = list_workspace_projects(
        db=db,
        user=current_user,
        workspace_id=workspace_id,
        include_archived=include_archived,
    )
    return ok(request, [item.model_dump(mode="json") for item in items])


@router.post("/workspaces/{workspace_id}/projects", status_code=status.HTTP_201_CREATED)
def create_project_route(
    workspace_id: uuid.UUID,
    payload: ProjectCreate,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Create a project inside a workspace (DEVELOPER+ required)."""
    item = create_project(
        db=db,
        user=current_user,
        workspace_id=workspace_id,
        payload=payload,
        ip_address=_client_ip(request),
    )
    return ok(request, item.model_dump(mode="json"))


@router.get("/projects/{project_id}")
def get_project_route(
    project_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Fetch a single project by ID (tenant isolated)."""
    item = get_project_detail(db=db, user=current_user, project_id=project_id)
    return ok(request, item.model_dump(mode="json"))


@router.patch("/projects/{project_id}")
def update_project_route(
    project_id: uuid.UUID,
    payload: ProjectUpdate,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Rename, describe, or archive/restore a project (DEVELOPER+ required)."""
    item = update_project(
        db=db,
        user=current_user,
        project_id=project_id,
        payload=payload,
        ip_address=_client_ip(request),
    )
    return ok(request, item.model_dump(mode="json"))


@router.delete("/projects/{project_id}")
def delete_project_route(
    project_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Delete a project permanently (ADMIN+ required)."""
    result = delete_project(
        db=db,
        user=current_user,
        project_id=project_id,
        ip_address=_client_ip(request),
    )
    return ok(request, result)


@router.get("/projects/{project_id}/history")
def get_project_history_route(
    project_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Return audit history events for a project."""
    items = get_project_history(db=db, user=current_user, project_id=project_id)
    return ok(request, [item.model_dump(mode="json") for item in items])
