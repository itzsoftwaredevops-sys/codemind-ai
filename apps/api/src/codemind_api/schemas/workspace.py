"""Workspace and workspace membership schemas."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from codemind_api.models.workspace import WorkspaceRole


class WorkspaceCreate(BaseModel):
    """Create workspace request."""

    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)


class WorkspaceUpdate(BaseModel):
    """Update workspace request."""

    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    ai_sharing_enabled: bool | None = None


class WorkspaceOut(BaseModel):
    """Workspace response including caller role and summary counts."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    description: str | None
    owner_id: uuid.UUID
    ai_sharing_enabled: bool
    role: str
    project_count: int
    member_count: int
    created_at: datetime
    updated_at: datetime


class WorkspaceMemberOut(BaseModel):
    """Workspace member summary."""

    id: uuid.UUID
    user_id: uuid.UUID
    email: EmailStr
    full_name: str
    role: str
    created_at: datetime


class WorkspaceMemberAddRequest(BaseModel):
    """Add an existing registered user to a workspace."""

    email: EmailStr
    role: WorkspaceRole = WorkspaceRole.DEVELOPER


class WorkspaceMemberRoleUpdate(BaseModel):
    """Change a workspace member's RBAC role."""

    role: WorkspaceRole
