"""Pydantic schemas for repository ingestion, explorer, and analysis run tracking."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class GitHubInspectRequest(BaseModel):
    """Request to preview metadata and branches for a GitHub repository."""

    repo_url: str = Field(min_length=3, max_length=500)
    github_token: str | None = Field(default=None, max_length=300)


class GitHubConnectRequest(BaseModel):
    """Request to connect a GitHub repository to a project and start ingestion."""

    repo_url: str = Field(min_length=3, max_length=500)
    branch: str | None = Field(default=None, min_length=1, max_length=120)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    github_token: str | None = Field(default=None, max_length=300)


class GitHubBranchOut(BaseModel):
    """GitHub branch summary."""

    name: str
    commit_sha: str


class GitHubInspectOut(BaseModel):
    """GitHub repository metadata preview (never includes credentials)."""

    owner: str
    repo: str
    full_name: str
    default_branch: str
    is_private: bool
    html_url: str
    description: str | None
    branches: list[GitHubBranchOut]


class RepositoryOut(BaseModel):
    """Connected or uploaded repository summary."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID
    project_id: uuid.UUID
    source_type: str
    name: str
    remote_url: str | None
    default_branch: str
    visibility: str
    created_at: datetime
    updated_at: datetime


class AnalysisJobOut(BaseModel):
    """Individual background stage progress record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    stage: str
    status: str
    progress_pct: int
    attempts: int
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None


class DetectedLanguageOut(BaseModel):
    """Aggregated language and framework detection result."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    language: str
    support_tier: str
    file_count: int
    line_count: int
    byte_count: int
    frameworks: list[str]


class AnalysisRunOut(BaseModel):
    """Analysis run status, jobs, languages, and coverage summary."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID
    project_id: uuid.UUID
    repository_id: uuid.UUID
    commit_id: uuid.UUID | None
    status: str
    coverage_summary: dict[str, Any]
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    jobs: list[AnalysisJobOut] = Field(default_factory=list)
    detected_languages: list[DetectedLanguageOut] = Field(default_factory=list)


class RepositoryFileOut(BaseModel):
    """Indexed repository file metadata."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    repository_id: uuid.UUID
    analysis_run_id: uuid.UUID
    path: str
    extension: str
    language: str | None
    support_tier: str
    size_bytes: int
    line_count: int
    sha256: str
    is_binary: bool
    is_ignored: bool
    is_manifest: bool


class RepositoryFileContentOut(BaseModel):
    """Safe text preview of an indexed source file."""

    file: RepositoryFileOut
    content: str
    truncated: bool


class RepositoryUploadOut(BaseModel):
    """Response returned after uploading or connecting a repository."""

    repository: RepositoryOut
    analysis_run: AnalysisRunOut
