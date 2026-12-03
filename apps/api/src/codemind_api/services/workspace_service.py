"""Workspace lifecycle and member RBAC service."""

from __future__ import annotations

import re
import secrets
import uuid

from fastapi import status
from sqlalchemy import func
from sqlalchemy.orm import Session

from codemind_api.core.dependencies import get_workspace_access
from codemind_api.core.exceptions import AppError
from codemind_api.models import (
    Project,
    User,
    Workspace,
    WorkspaceMember,
    WorkspaceRole,
)
from codemind_api.schemas.workspace import (
    WorkspaceCreate,
    WorkspaceMemberAddRequest,
    WorkspaceMemberOut,
    WorkspaceMemberRoleUpdate,
    WorkspaceOut,
    WorkspaceUpdate,
)
from codemind_api.services.audit_service import record_audit_event


def slugify_name(name: str, fallback: str = "workspace") -> str:
    """Create a URL-safe slug from a human-readable name."""
    cleaned = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return cleaned[:100] or fallback


def _unique_workspace_slug(db: Session, name: str) -> str:
    base = slugify_name(name, "workspace")
    candidate = base
    while db.query(Workspace.id).filter(Workspace.slug == candidate).first() is not None:
        candidate = f"{base}-{secrets.token_hex(3)}"
    return candidate


def _build_workspace_out(db: Session, workspace: Workspace, role: str) -> WorkspaceOut:
    project_count = (
        db.query(func.count(Project.id))
        .filter(Project.workspace_id == workspace.id)
        .scalar()
        or 0
    )
    member_count = (
        db.query(func.count(WorkspaceMember.id))
        .filter(WorkspaceMember.workspace_id == workspace.id)
        .scalar()
        or 0
    )
    return WorkspaceOut(
        id=workspace.id,
        name=workspace.name,
        slug=workspace.slug,
        description=workspace.description,
        owner_id=workspace.owner_id,
        ai_sharing_enabled=workspace.ai_sharing_enabled,
        role=role,
        project_count=int(project_count),
        member_count=int(member_count),
        created_at=workspace.created_at,
        updated_at=workspace.updated_at,
    )


def create_default_workspace_for_user(*, db: Session, user: User) -> Workspace:
    """Provision an initial personal workspace during registration."""
    workspace = Workspace(
        name=f"{user.full_name.split()[0]}'s Workspace",
        slug=_unique_workspace_slug(db, f"{user.full_name}-workspace"),
        description="Default personal engineering workspace",
        owner_id=user.id,
        ai_sharing_enabled=False,
    )
    db.add(workspace)
    db.flush()

    membership = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=user.id,
        role=WorkspaceRole.WORKSPACE_OWNER.value,
        invited_by=user.id,
    )
    db.add(membership)
    db.flush()
    return workspace


def list_user_workspaces(*, db: Session, user: User) -> list[WorkspaceOut]:
    """List workspaces the current user belongs to."""
    rows = (
        db.query(Workspace, WorkspaceMember.role)
        .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
        .filter(WorkspaceMember.user_id == user.id)
        .order_by(Workspace.created_at.desc())
        .all()
    )
    return [_build_workspace_out(db, ws, role) for ws, role in rows]


def create_workspace(
    *,
    db: Session,
    user: User,
    payload: WorkspaceCreate,
    ip_address: str | None,
) -> WorkspaceOut:
    """Create a new workspace owned by the authenticated user."""
    workspace = Workspace(
        name=payload.name.strip(),
        slug=_unique_workspace_slug(db, payload.name),
        description=payload.description.strip() if payload.description else None,
        owner_id=user.id,
        ai_sharing_enabled=False,
    )
    db.add(workspace)
    db.flush()

    member = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=user.id,
        role=WorkspaceRole.WORKSPACE_OWNER.value,
        invited_by=user.id,
    )
    db.add(member)
    record_audit_event(
        db,
        action="WORKSPACE_CREATED",
        resource_type="workspace",
        resource_id=str(workspace.id),
        workspace_id=workspace.id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details={"name": workspace.name},
    )
    db.commit()
    db.refresh(workspace)
    return _build_workspace_out(db, workspace, WorkspaceRole.WORKSPACE_OWNER.value)


def get_workspace_detail(
    *,
    db: Session,
    user: User,
    workspace_id: uuid.UUID,
) -> WorkspaceOut:
    """Return workspace details if caller is a member."""
    workspace = db.get(Workspace, workspace_id)
    if workspace is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="WORKSPACE_NOT_FOUND",
            message="Workspace not found.",
        )
    role = get_workspace_access(
        db=db,
        user=user,
        workspace_id=workspace_id,
        min_role=WorkspaceRole.VIEWER.value,
    )
    return _build_workspace_out(db, workspace, role)


def update_workspace(
    *,
    db: Session,
    user: User,
    workspace_id: uuid.UUID,
    payload: WorkspaceUpdate,
    ip_address: str | None,
) -> WorkspaceOut:
    """Update workspace metadata or AI egress policy (requires ADMIN+)."""
    workspace = db.get(Workspace, workspace_id)
    if workspace is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="WORKSPACE_NOT_FOUND",
            message="Workspace not found.",
        )
    role = get_workspace_access(
        db=db,
        user=user,
        workspace_id=workspace_id,
        min_role=WorkspaceRole.ADMIN.value,
    )

    if payload.ai_sharing_enabled is not None and role not in {
        WorkspaceRole.WORKSPACE_OWNER.value,
        "SUPER_ADMIN",
    }:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="INSUFFICIENT_ROLE",
            message="Only workspace owners may modify AI external sharing policy.",
        )

    if payload.name is not None:
        workspace.name = payload.name.strip()
    if payload.description is not None:
        workspace.description = payload.description.strip() or None
    if payload.ai_sharing_enabled is not None:
        workspace.ai_sharing_enabled = payload.ai_sharing_enabled

    record_audit_event(
        db,
        action="WORKSPACE_UPDATED",
        resource_type="workspace",
        resource_id=str(workspace.id),
        workspace_id=workspace.id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details={"name": workspace.name, "ai_sharing_enabled": workspace.ai_sharing_enabled},
    )
    db.commit()
    db.refresh(workspace)
    return _build_workspace_out(db, workspace, role)


def list_workspace_members(
    *,
    db: Session,
    user: User,
    workspace_id: uuid.UUID,
) -> list[WorkspaceMemberOut]:
    """List members of a workspace (requires VIEWER+)."""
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
    rows = (
        db.query(WorkspaceMember, User)
        .join(User, User.id == WorkspaceMember.user_id)
        .filter(WorkspaceMember.workspace_id == workspace_id)
        .order_by(WorkspaceMember.created_at.asc())
        .all()
    )
    return [
        WorkspaceMemberOut(
            id=member.id,
            user_id=member.user_id,
            email=u.email,
            full_name=u.full_name,
            role=member.role,
            created_at=member.created_at,
        )
        for member, u in rows
    ]


def add_workspace_member(
    *,
    db: Session,
    user: User,
    workspace_id: uuid.UUID,
    payload: WorkspaceMemberAddRequest,
    ip_address: str | None,
) -> WorkspaceMemberOut:
    """Add an existing user to a workspace (requires ADMIN+)."""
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
        min_role=WorkspaceRole.ADMIN.value,
    )
    if payload.role == WorkspaceRole.WORKSPACE_OWNER:
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_ROLE_ASSIGNMENT",
            message="Cannot directly assign WORKSPACE_OWNER role.",
        )

    target_user = (
        db.query(User).filter(User.email == payload.email.strip().lower()).one_or_none()
    )
    if target_user is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="TARGET_USER_NOT_FOUND",
            message="No registered user exists with that email address.",
        )

    existing = (
        db.query(WorkspaceMember)
        .filter(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == target_user.id,
        )
        .one_or_none()
    )
    if existing is not None:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="MEMBER_ALREADY_EXISTS",
            message="User is already a member of this workspace.",
        )

    member = WorkspaceMember(
        workspace_id=workspace_id,
        user_id=target_user.id,
        role=payload.role.value,
        invited_by=user.id,
    )
    db.add(member)
    record_audit_event(
        db,
        action="WORKSPACE_MEMBER_ADDED",
        resource_type="workspace_member",
        resource_id=str(target_user.id),
        workspace_id=workspace_id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details={"member_email": target_user.email, "role": payload.role.value},
    )
    db.commit()
    db.refresh(member)

    return WorkspaceMemberOut(
        id=member.id,
        user_id=member.user_id,
        email=target_user.email,
        full_name=target_user.full_name,
        role=member.role,
        created_at=member.created_at,
    )


def update_workspace_member_role(
    *,
    db: Session,
    user: User,
    workspace_id: uuid.UUID,
    member_user_id: uuid.UUID,
    payload: WorkspaceMemberRoleUpdate,
    ip_address: str | None,
) -> WorkspaceMemberOut:
    """Update a workspace member's RBAC role (requires ADMIN+; owner cannot be demoted)."""
    get_workspace_access(
        db=db,
        user=user,
        workspace_id=workspace_id,
        min_role=WorkspaceRole.ADMIN.value,
    )
    member = (
        db.query(WorkspaceMember)
        .filter(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == member_user_id,
        )
        .one_or_none()
    )
    if member is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="MEMBER_NOT_FOUND",
            message="Workspace member not found.",
        )
    if member.role == WorkspaceRole.WORKSPACE_OWNER.value:
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="CANNOT_MODIFY_OWNER",
            message="Workspace owner role cannot be modified.",
        )
    if payload.role == WorkspaceRole.WORKSPACE_OWNER:
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_ROLE_ASSIGNMENT",
            message="Cannot promote member to WORKSPACE_OWNER via role update.",
        )

    member.role = payload.role.value
    target_user = db.get(User, member_user_id)
    record_audit_event(
        db,
        action="WORKSPACE_MEMBER_ROLE_UPDATED",
        resource_type="workspace_member",
        resource_id=str(member_user_id),
        workspace_id=workspace_id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details={"role": member.role},
    )
    db.commit()
    db.refresh(member)

    return WorkspaceMemberOut(
        id=member.id,
        user_id=member.user_id,
        email=target_user.email if target_user else "unknown@invalid",
        full_name=target_user.full_name if target_user else "Unknown",
        role=member.role,
        created_at=member.created_at,
    )


def remove_workspace_member(
    *,
    db: Session,
    user: User,
    workspace_id: uuid.UUID,
    member_user_id: uuid.UUID,
    ip_address: str | None,
) -> dict[str, str]:
    """Remove a non-owner member from a workspace (requires ADMIN+)."""
    get_workspace_access(
        db=db,
        user=user,
        workspace_id=workspace_id,
        min_role=WorkspaceRole.ADMIN.value,
    )
    member = (
        db.query(WorkspaceMember)
        .filter(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == member_user_id,
        )
        .one_or_none()
    )
    if member is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="MEMBER_NOT_FOUND",
            message="Workspace member not found.",
        )
    if member.role == WorkspaceRole.WORKSPACE_OWNER.value:
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="CANNOT_REMOVE_OWNER",
            message="Workspace owner cannot be removed from their workspace.",
        )

    db.delete(member)
    record_audit_event(
        db,
        action="WORKSPACE_MEMBER_REMOVED",
        resource_type="workspace_member",
        resource_id=str(member_user_id),
        workspace_id=workspace_id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details={"removed_user_id": str(member_user_id)},
    )
    db.commit()
    return {"message": "Workspace member removed."}
