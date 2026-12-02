"""Project management service with tenant isolation and audit history."""

from __future__ import annotations

import secrets
import uuid

from fastapi import status
from sqlalchemy.orm import Session

from codemind_api.core.dependencies import get_authorized_project, get_workspace_access
from codemind_api.core.exceptions import AppError
from codemind_api.models import (
    AuditLog,
    Project,
    ProjectStatus,
    User,
    Workspace,
    WorkspaceRole,
)
from codemind_api.schemas.project import AuditEventOut, ProjectCreate, ProjectOut, ProjectUpdate
from codemind_api.services.audit_service import record_audit_event
from codemind_api.services.workspace_service import slugify_name


def _unique_project_slug(db: Session, workspace_id: uuid.UUID, name: str) -> str:
    base = slugify_name(name, "project")
    candidate = base
    while (
        db.query(Project.id)
        .filter(Project.workspace_id == workspace_id, Project.slug == candidate)
        .first()
        is not None
    ):
        candidate = f"{base}-{secrets.token_hex(3)}"
    return candidate


def list_workspace_projects(
    *,
    db: Session,
    user: User,
    workspace_id: uuid.UUID,
    include_archived: bool = True,
) -> list[ProjectOut]:
    """List projects belonging to a workspace after checking VIEWER+ access."""
    workspace = db.get(Workspace, workspace_id)
    if workspace is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="WORKSPACE_NOT_FOUND",
            message="Workspace not found.",
        )
    get_workspace_access(
        db=db,
        user=user,
        workspace_id=workspace_id,
        min_role=WorkspaceRole.VIEWER.value,
    )

    query = db.query(Project).filter(Project.workspace_id == workspace_id)
    if not include_archived:
        query = query.filter(Project.status == ProjectStatus.ACTIVE.value)
    projects = query.order_by(Project.updated_at.desc()).all()
    return [ProjectOut.model_validate(p) for p in projects]


def create_project(
    *,
    db: Session,
    user: User,
    workspace_id: uuid.UUID,
    payload: ProjectCreate,
    ip_address: str | None,
) -> ProjectOut:
    """Create a project inside a workspace (requires DEVELOPER+)."""
    workspace = db.get(Workspace, workspace_id)
    if workspace is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="WORKSPACE_NOT_FOUND",
            message="Workspace not found.",
        )
    get_workspace_access(
        db=db,
        user=user,
        workspace_id=workspace_id,
        min_role=WorkspaceRole.DEVELOPER.value,
    )

    project = Project(
        workspace_id=workspace_id,
        name=payload.name.strip(),
        slug=_unique_project_slug(db, workspace_id, payload.name),
        description=payload.description.strip() if payload.description else None,
        status=ProjectStatus.ACTIVE.value,
        created_by=user.id,
    )
    db.add(project)
    db.flush()

    record_audit_event(
        db,
        action="PROJECT_CREATED",
        resource_type="project",
        resource_id=str(project.id),
        workspace_id=workspace_id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details={"name": project.name, "slug": project.slug},
    )
    db.commit()
    db.refresh(project)
    return ProjectOut.model_validate(project)


def get_project_detail(
    *,
    db: Session,
    user: User,
    project_id: uuid.UUID,
) -> ProjectOut:
    """Get a single project if caller belongs to its owning workspace."""
    project, _ = get_authorized_project(
        db=db,
        user=user,
        project_id=project_id,
        min_role=WorkspaceRole.VIEWER.value,
    )
    return ProjectOut.model_validate(project)


def update_project(
    *,
    db: Session,
    user: User,
    project_id: uuid.UUID,
    payload: ProjectUpdate,
    ip_address: str | None,
) -> ProjectOut:
    """Rename, update description, or archive/restore a project (requires DEVELOPER+)."""
    project, _ = get_authorized_project(
        db=db,
        user=user,
        project_id=project_id,
        min_role=WorkspaceRole.DEVELOPER.value,
    )
    changes: dict[str, object] = {}
    if payload.name is not None:
        new_name = payload.name.strip()
        if new_name != project.name:
            changes["previous_name"] = project.name
            changes["name"] = new_name
            project.name = new_name
    if payload.description is not None:
        project.description = payload.description.strip() or None
        changes["description_updated"] = True
    if payload.status is not None and payload.status.value != project.status:
        changes["previous_status"] = project.status
        changes["status"] = payload.status.value
        project.status = payload.status.value

    action = (
        "PROJECT_ARCHIVED"
        if changes.get("status") == ProjectStatus.ARCHIVED.value
        else "PROJECT_UPDATED"
    )
    record_audit_event(
        db,
        action=action,
        resource_type="project",
        resource_id=str(project.id),
        workspace_id=project.workspace_id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details=changes,
    )
    db.commit()
    db.refresh(project)
    return ProjectOut.model_validate(project)


def delete_project(
    *,
    db: Session,
    user: User,
    project_id: uuid.UUID,
    ip_address: str | None,
) -> dict[str, str]:
    """Permanently delete a project (requires ADMIN+ role)."""
    project, _ = get_authorized_project(
        db=db,
        user=user,
        project_id=project_id,
        min_role=WorkspaceRole.ADMIN.value,
    )
    deleted_name = project.name
    workspace_id = project.workspace_id
    pid_str = str(project.id)

    db.delete(project)
    record_audit_event(
        db,
        action="PROJECT_DELETED",
        resource_type="project",
        resource_id=pid_str,
        workspace_id=workspace_id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details={"name": deleted_name},
    )
    db.commit()
    return {"message": f"Project '{deleted_name}' deleted."}


def get_project_history(
    *,
    db: Session,
    user: User,
    project_id: uuid.UUID,
) -> list[AuditEventOut]:
    """Return audit trail events for a project (requires VIEWER+)."""
    project, _ = get_authorized_project(
        db=db,
        user=user,
        project_id=project_id,
        min_role=WorkspaceRole.VIEWER.value,
    )
    events = (
        db.query(AuditLog)
        .filter(
            AuditLog.workspace_id == project.workspace_id,
            AuditLog.resource_type == "project",
            AuditLog.resource_id == str(project.id),
        )
        .order_by(AuditLog.created_at.desc())
        .limit(100)
        .all()
    )
    return [AuditEventOut.model_validate(e) for e in events]
