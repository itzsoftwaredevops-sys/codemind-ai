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


class NavProjectSummary(BaseModel):
    """Bounded project entry for dashboard, pickers, and command palette."""

    id: uuid.UUID
    workspace_id: uuid.UUID
    workspace_name: str
    name: str
    slug: str
    description: str | None = None
    status: str
    repository_count: int
    completed_runs_count: int
    latest_run_id: uuid.UUID | None = None
    latest_run_status: str | None = None
    latest_run_at: datetime | None = None


class NavLanguageSummary(BaseModel):
    """Compact detected language pill for navigation run summaries."""

    language: str
    support_tier: str
    file_count: int


class NavRunSummary(BaseModel):
    """Bounded analysis run entry for module pickers and dashboard recents."""

    id: uuid.UUID
    project_id: uuid.UUID
    project_name: str
    workspace_id: uuid.UUID
    workspace_name: str
    repository_id: uuid.UUID
    repository_name: str
    source_type: str
    default_branch: str
    status: str
    error_message: str | None = None
    created_at: datetime
    completed_at: datetime | None = None
    detected_languages: list[NavLanguageSummary] = Field(default_factory=list)


class NavigationSummaryOut(BaseModel):
    """Single bounded query replacing N*M workspace/project/run fan-out."""

    workspaces: list[WorkspaceOut]
    recent_projects: list[NavProjectSummary]
    recent_runs: list[NavRunSummary]
