"""Repository ingestion, GitHub inspection, analysis run, and explorer endpoints."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, File, Form, Query, Request, UploadFile, status

from codemind_api.core.dependencies import ActiveSettings, CurrentUser, DbSession
from codemind_api.schemas.common import ok
from codemind_api.schemas.repository import GitHubConnectRequest, GitHubInspectRequest
from codemind_api.services.repository_service import (
    connect_github_repository,
    get_analysis_run_detail,
    get_repository_detail,
    get_repository_file_content,
    inspect_github_repository,
    list_project_analysis_runs,
    list_project_repositories,
    list_repository_tree,
    trigger_repository_reanalyze,
    upload_zip_repository,
)

router = APIRouter(tags=["repositories"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get("/projects/{project_id}/repositories")
def list_repositories_route(
    project_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """List repositories attached to a project."""
    items = list_project_repositories(db=db, user=current_user, project_id=project_id)
    return ok(request, [item.model_dump(mode="json") for item in items])


@router.post(
    "/projects/{project_id}/repositories/upload",
    status_code=status.HTTP_202_ACCEPTED,
)
async def upload_repository_zip_route(
    project_id: uuid.UUID,
    request: Request,
    background_tasks: BackgroundTasks,
    db: DbSession,
    current_user: CurrentUser,
    settings: ActiveSettings,
    file: Annotated[UploadFile, File(...)],
    name: Annotated[str | None, Form()] = None,
) -> dict[str, object]:
    """Upload a ZIP archive repository and initiate background ingestion."""
    result = await upload_zip_repository(
        db=db,
        user=current_user,
        project_id=project_id,
        file=file,
        name=name,
        background_tasks=background_tasks,
        settings=settings,
        ip_address=_client_ip(request),
    )
    return ok(request, result.model_dump(mode="json"))


@router.post("/github/inspect")
def inspect_github_route(
    payload: GitHubInspectRequest,
    request: Request,
    _current_user: CurrentUser,
) -> dict[str, object]:
    """Inspect public or authorized GitHub repository metadata and branches."""
    result = inspect_github_repository(payload=payload)
    return ok(request, result.model_dump(mode="json"))


@router.post(
    "/projects/{project_id}/repositories/github",
    status_code=status.HTTP_202_ACCEPTED,
)
def connect_github_route(
    project_id: uuid.UUID,
    payload: GitHubConnectRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: DbSession,
    current_user: CurrentUser,
    settings: ActiveSettings,
) -> dict[str, object]:
    """Connect a GitHub repository and initiate background ingestion."""
    result = connect_github_repository(
        db=db,
        user=current_user,
        project_id=project_id,
        payload=payload,
        background_tasks=background_tasks,
        settings=settings,
        ip_address=_client_ip(request),
    )
    return ok(request, result.model_dump(mode="json"))


@router.get("/repositories/{repo_id}")
def get_repository_route(
    repo_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Get repository metadata."""
    item = get_repository_detail(db=db, user=current_user, repo_id=repo_id)
    return ok(request, item.model_dump(mode="json"))


@router.post("/repositories/{repo_id}/analyze", status_code=status.HTTP_202_ACCEPTED)
def trigger_analyze_route(
    repo_id: uuid.UUID,
    request: Request,
    background_tasks: BackgroundTasks,
    db: DbSession,
    current_user: CurrentUser,
    settings: ActiveSettings,
) -> dict[str, object]:
    """Trigger a new ingestion/analysis run on an existing repository."""
    run = trigger_repository_reanalyze(
        db=db,
        user=current_user,
        repo_id=repo_id,
        background_tasks=background_tasks,
        settings=settings,
        ip_address=_client_ip(request),
    )
    return ok(request, run.model_dump(mode="json"))


@router.get("/repositories/{repo_id}/tree")
def get_repository_tree_route(
    repo_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
    run_id: Annotated[uuid.UUID | None, Query()] = None,
    search: Annotated[str | None, Query()] = None,
    language: Annotated[str | None, Query()] = None,
) -> dict[str, object]:
    """List indexed repository files for an analysis run."""
    items = list_repository_tree(
        db=db,
        user=current_user,
        repo_id=repo_id,
        run_id=run_id,
        search=search,
        language=language,
    )
    return ok(request, [item.model_dump(mode="json") for item in items])


@router.get("/repositories/{repo_id}/files/{file_id}/content")
def get_repository_file_content_route(
    repo_id: uuid.UUID,
    file_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
    settings: ActiveSettings,
) -> dict[str, object]:
    """Fetch source file text preview from isolated repository storage."""
    item = get_repository_file_content(
        db=db,
        user=current_user,
        repo_id=repo_id,
        file_id=file_id,
        settings=settings,
    )
    return ok(request, item.model_dump(mode="json"))


@router.get("/projects/{project_id}/analysis-runs")
def list_project_runs_route(
    project_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """List all analysis runs for a project."""
    items = list_project_analysis_runs(db=db, user=current_user, project_id=project_id)
    return ok(request, [item.model_dump(mode="json") for item in items])


@router.get("/analysis-runs/{run_id}")
def get_analysis_run_route(
    run_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Get status, jobs, detected languages, and framework coverage for an analysis run."""
    item = get_analysis_run_detail(db=db, user=current_user, run_id=run_id)
    return ok(request, item.model_dump(mode="json"))
