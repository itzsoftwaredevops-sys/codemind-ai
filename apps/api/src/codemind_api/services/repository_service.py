"""Repository ingestion, job dispatch, and explorer service."""

from __future__ import annotations

import logging
import socket
import uuid
import zipfile
from pathlib import Path
from urllib.parse import urlparse

import httpx
from analysis_core.ingestion.archive import (
    ArchiveLimits,
    ArchiveSecurityError,
    get_run_snapshot_dir,
)
from analysis_core.ingestion.github_connector import (
    GitHubConnector,
    GitHubConnectorError,
    parse_github_target,
)
from analysis_core.ingestion.storage import (
    GCSStorageBackend,
    StorageBackendError,
    build_storage_backend,
    is_gcs_uri,
)
from codemind_worker.ingestion_pipeline import execute_ingestion_run
from codemind_worker.tasks import ingest_repository_task
from fastapi import BackgroundTasks, UploadFile, status
from sqlalchemy.orm import Session, selectinload

from codemind_api.config import PlatformSettings
from codemind_api.core.dependencies import get_authorized_project, get_workspace_access
from codemind_api.core.exceptions import AppError
from codemind_api.database import get_session_factory
from codemind_api.models import (
    AnalysisJob,
    AnalysisJobStage,
    AnalysisRun,
    AnalysisRunStatus,
    Repository,
    RepositoryFile,
    RepositorySourceType,
    User,
    WorkspaceRole,
)
from codemind_api.schemas.repository import (
    AnalysisRunOut,
    GitHubBranchOut,
    GitHubConnectRequest,
    GitHubInspectOut,
    GitHubInspectRequest,
    RepositoryFileContentOut,
    RepositoryFileOut,
    RepositoryOut,
    RepositoryUploadOut,
)
from codemind_api.services.audit_service import record_audit_event

logger = logging.getLogger(__name__)

MAX_PREVIEW_BYTES = 512 * 1024


def _is_redis_reachable(redis_url: str) -> bool:
    parsed = urlparse(redis_url)
    host = parsed.hostname or "localhost"
    port = parsed.port or 6379
    try:
        with socket.create_connection((host, port), timeout=0.35):
            return True
    except OSError:
        return False


def _run_inline_ingestion(
    *,
    run_id: uuid.UUID,
    archive_path: Path | str | None,
    settings: PlatformSettings,
    github_token: str | None = None,
    github_transport: httpx.BaseTransport | None = None,
) -> None:
    """Execute the worker ingestion pipeline inside a background task session."""
    limits = ArchiveLimits(
        max_upload_bytes=settings.max_upload_size_mb * 1024 * 1024,
        max_extracted_bytes=settings.max_extracted_size_mb * 1024 * 1024,
        max_files=settings.max_archive_files,
    )
    db = get_session_factory()()
    try:
        execute_ingestion_run(
            db,
            run_id=run_id,
            archive_path=archive_path,
            storage_root=Path(settings.storage_root),
            limits=limits,
            storage_backend=settings.storage_backend,
            gcs_bucket_name=settings.gcs_bucket_name,
            github_token=github_token,
            github_transport=github_transport,
        )
    except (ArchiveSecurityError, GitHubConnectorError, StorageBackendError) as exc:
        logger.warning("Ingestion rejected for run %s: %s", run_id, exc.code)
    except Exception:
        logger.exception("Inline background ingestion failed for run %s", run_id)
    finally:
        db.close()


def _dispatch_ingestion_job(
    *,
    background_tasks: BackgroundTasks,
    settings: PlatformSettings,
    run_id: uuid.UUID,
    archive_path: Path | str | None,
    github_token: str | None = None,
    github_transport: httpx.BaseTransport | None = None,
) -> None:
    """Dispatch ingestion via Celery when Redis is active, or inline BackgroundTasks."""
    mode = settings.job_dispatch_mode.strip().lower()
    use_celery = False
    if mode == "celery":
        use_celery = True
    elif mode == "auto" and github_transport is None:
        use_celery = _is_redis_reachable(settings.redis_url)

    if use_celery:
        ingest_repository_task.delay(
            analysis_run_id=str(run_id),
            archive_path=str(archive_path) if archive_path else None,
            github_token=github_token,
        )
        return

    background_tasks.add_task(
        _run_inline_ingestion,
        run_id=run_id,
        archive_path=archive_path,
        settings=settings,
        github_token=github_token,
        github_transport=github_transport,
    )


def _get_authorized_repository(
    *,
    db: Session,
    user: User,
    repo_id: uuid.UUID,
    min_role: str,
) -> Repository:
    repo = db.get(Repository, repo_id)
    if repo is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="REPOSITORY_NOT_FOUND",
            message="Repository not found.",
        )
    get_workspace_access(
        db=db,
        user=user,
        workspace_id=repo.workspace_id,
        min_role=min_role,
    )
    return repo


def _load_run_out(db: Session, run_id: uuid.UUID) -> AnalysisRunOut:
    run = (
        db.query(AnalysisRun)
        .options(
            selectinload(AnalysisRun.jobs),
            selectinload(AnalysisRun.detected_languages),
        )
        .filter(AnalysisRun.id == run_id)
        .one()
    )
    return AnalysisRunOut.model_validate(run)


def list_project_repositories(
    *,
    db: Session,
    user: User,
    project_id: uuid.UUID,
) -> list[RepositoryOut]:
    """List repositories belonging to a project (VIEWER+ required)."""
    project, _ = get_authorized_project(
        db=db,
        user=user,
        project_id=project_id,
        min_role=WorkspaceRole.VIEWER.value,
    )
    repos = (
        db.query(Repository)
        .filter(Repository.project_id == project.id)
        .order_by(Repository.created_at.desc())
        .all()
    )
    return [RepositoryOut.model_validate(r) for r in repos]


def get_repository_detail(
    *,
    db: Session,
    user: User,
    repo_id: uuid.UUID,
) -> RepositoryOut:
    """Return repository metadata (VIEWER+ required)."""
    repo = _get_authorized_repository(
        db=db,
        user=user,
        repo_id=repo_id,
        min_role=WorkspaceRole.VIEWER.value,
    )
    return RepositoryOut.model_validate(repo)


async def upload_zip_repository(
    *,
    db: Session,
    user: User,
    project_id: uuid.UUID,
    file: UploadFile,
    name: str | None,
    background_tasks: BackgroundTasks,
    settings: PlatformSettings,
    ip_address: str | None,
) -> RepositoryUploadOut:
    """Accept a ZIP upload, validate limits, persist records, and queue ingestion."""
    project, _ = get_authorized_project(
        db=db,
        user=user,
        project_id=project_id,
        min_role=WorkspaceRole.DEVELOPER.value,
    )

    filename = (file.filename or "repository.zip").strip()
    if not filename.lower().endswith(".zip"):
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="UNSUPPORTED_ARCHIVE_FORMAT",
            message="Only .zip repository archives are supported.",
        )

    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    storage_root = Path(settings.storage_root)
    tmp_dir = storage_root / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_zip = tmp_dir / f"{uuid.uuid4()}_upload.zip"

    total_read = 0
    try:
        with tmp_zip.open("wb") as out_fh:
            while True:
                chunk = await file.read(65_536)
                if not chunk:
                    break
                total_read += len(chunk)
                if total_read > max_bytes:
                    raise AppError(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        code="ARCHIVE_TOO_LARGE",
                        message=(
                            f"Uploaded archive exceeds {settings.max_upload_size_mb} MB limit."
                        ),
                    )
                out_fh.write(chunk)
        if total_read == 0 or not zipfile.is_zipfile(tmp_zip):
            raise AppError(
                status_code=status.HTTP_400_BAD_REQUEST,
                code="INVALID_ARCHIVE",
                message="Uploaded file is not a valid ZIP archive.",
            )
    except Exception:
        tmp_zip.unlink(missing_ok=True)
        raise

    repo_name = (name or Path(filename).stem).strip()[:200] or "uploaded-repository"
    repo = Repository(
        workspace_id=project.workspace_id,
        project_id=project.id,
        source_type=RepositorySourceType.ZIP.value,
        name=repo_name,
        default_branch="main",
        visibility="PRIVATE",
    )
    db.add(repo)
    db.flush()

    run = AnalysisRun(
        workspace_id=project.workspace_id,
        project_id=project.id,
        repository_id=repo.id,
        triggered_by=user.id,
        status=AnalysisRunStatus.QUEUED.value,
        coverage_summary={},
    )
    db.add(run)
    db.flush()

    job = AnalysisJob(
        analysis_run_id=run.id,
        stage=AnalysisJobStage.INGEST.value,
        status="QUEUED",
        progress_pct=0,
    )
    db.add(job)

    record_audit_event(
        db,
        action="REPOSITORY_ZIP_UPLOADED",
        resource_type="repository",
        resource_id=str(repo.id),
        workspace_id=project.workspace_id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details={"name": repo.name, "size_bytes": total_read},
    )
    db.commit()

    storage = build_storage_backend(
        backend=settings.storage_backend,
        storage_root=storage_root,
        gcs_bucket_name=settings.gcs_bucket_name,
    )
    archive_ref: Path | str = tmp_zip
    if storage.backend_name == "gcs":
        try:
            archive_ref = storage.store_archive(tmp_zip, f"{run.id.hex}_upload.zip")
        finally:
            tmp_zip.unlink(missing_ok=True)

    _dispatch_ingestion_job(
        background_tasks=background_tasks,
        settings=settings,
        run_id=run.id,
        archive_path=archive_ref,
    )

    return RepositoryUploadOut(
        repository=RepositoryOut.model_validate(repo),
        analysis_run=_load_run_out(db, run.id),
    )


def inspect_github_repository(
    *,
    payload: GitHubInspectRequest,
    transport: httpx.BaseTransport | None = None,
) -> GitHubInspectOut:
    """Fetch GitHub repository metadata and branches safely without persisting credentials."""
    connector = GitHubConnector(token=payload.github_token, transport=transport)
    try:
        meta = connector.fetch_repository(payload.repo_url)
        branches = connector.list_branches(payload.repo_url)
    except GitHubConnectorError as exc:
        http_status = (
            status.HTTP_404_NOT_FOUND
            if exc.code == "GITHUB_REPO_NOT_FOUND"
            else status.HTTP_400_BAD_REQUEST
        )
        raise AppError(status_code=http_status, code=exc.code, message=exc.message) from exc

    return GitHubInspectOut(
        owner=meta.owner,
        repo=meta.repo,
        full_name=meta.full_name,
        default_branch=meta.default_branch,
        is_private=meta.is_private,
        html_url=meta.html_url,
        description=meta.description,
        branches=[GitHubBranchOut(name=b.name, commit_sha=b.commit_sha) for b in branches],
    )


def connect_github_repository(
    *,
    db: Session,
    user: User,
    project_id: uuid.UUID,
    payload: GitHubConnectRequest,
    background_tasks: BackgroundTasks,
    settings: PlatformSettings,
    ip_address: str | None,
    transport: httpx.BaseTransport | None = None,
) -> RepositoryUploadOut:
    """Connect a GitHub repository to a project and dispatch ingestion."""
    project, _ = get_authorized_project(
        db=db,
        user=user,
        project_id=project_id,
        min_role=WorkspaceRole.DEVELOPER.value,
    )

    try:
        owner, repo_slug = parse_github_target(payload.repo_url)
        connector = GitHubConnector(token=payload.github_token, transport=transport)
        meta = connector.fetch_repository(f"{owner}/{repo_slug}")
    except GitHubConnectorError as exc:
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code=exc.code,
            message=exc.message,
        ) from exc

    selected_branch = (payload.branch or meta.default_branch).strip()
    existing_repo = (
        db.query(Repository)
        .filter(
            Repository.project_id == project.id,
            Repository.source_type == RepositorySourceType.GITHUB.value,
            Repository.remote_url == meta.html_url,
            Repository.default_branch == selected_branch,
        )
        .order_by(Repository.created_at.asc())
        .first()
    )
    reused_existing = existing_repo is not None
    if existing_repo is not None:
        repo = existing_repo
        repo.visibility = "PRIVATE" if meta.is_private else "PUBLIC"
    else:
        repo = Repository(
            workspace_id=project.workspace_id,
            project_id=project.id,
            source_type=RepositorySourceType.GITHUB.value,
            name=(payload.name or meta.full_name).strip()[:200],
            remote_url=meta.html_url,
            default_branch=selected_branch,
            visibility="PRIVATE" if meta.is_private else "PUBLIC",
        )
        db.add(repo)
    db.flush()

    run = AnalysisRun(
        workspace_id=project.workspace_id,
        project_id=project.id,
        repository_id=repo.id,
        triggered_by=user.id,
        status=AnalysisRunStatus.QUEUED.value,
        coverage_summary={},
    )
    db.add(run)
    db.flush()

    job = AnalysisJob(
        analysis_run_id=run.id,
        stage=AnalysisJobStage.INGEST.value,
        status="QUEUED",
        progress_pct=0,
    )
    db.add(job)

    record_audit_event(
        db,
        action=(
            "REPOSITORY_GITHUB_REANALYZED"
            if reused_existing
            else "REPOSITORY_GITHUB_CONNECTED"
        ),
        resource_type="repository",
        resource_id=str(repo.id),
        workspace_id=project.workspace_id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details={
            "remote_url": meta.html_url,
            "branch": selected_branch,
            "reused_existing_repository": reused_existing,
        },
    )
    db.commit()

    _dispatch_ingestion_job(
        background_tasks=background_tasks,
        settings=settings,
        run_id=run.id,
        archive_path=None,
        github_token=payload.github_token,
        github_transport=transport,
    )

    return RepositoryUploadOut(
        repository=RepositoryOut.model_validate(repo),
        analysis_run=_load_run_out(db, run.id),
    )


def trigger_repository_reanalyze(
    *,
    db: Session,
    user: User,
    repo_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    settings: PlatformSettings,
    ip_address: str | None,
) -> AnalysisRunOut:
    """Create a fresh analysis run from an existing repository snapshot or GitHub remote."""
    repo = _get_authorized_repository(
        db=db,
        user=user,
        repo_id=repo_id,
        min_role=WorkspaceRole.DEVELOPER.value,
    )

    run = AnalysisRun(
        workspace_id=repo.workspace_id,
        project_id=repo.project_id,
        repository_id=repo.id,
        triggered_by=user.id,
        status=AnalysisRunStatus.QUEUED.value,
        coverage_summary={},
    )
    db.add(run)
    db.flush()

    job = AnalysisJob(
        analysis_run_id=run.id,
        stage=AnalysisJobStage.INGEST.value,
        status="QUEUED",
        progress_pct=0,
    )
    db.add(job)

    record_audit_event(
        db,
        action="ANALYSIS_RUN_TRIGGERED",
        resource_type="analysis_run",
        resource_id=str(run.id),
        workspace_id=repo.workspace_id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details={"repository_id": str(repo.id)},
    )
    db.commit()

    _dispatch_ingestion_job(
        background_tasks=background_tasks,
        settings=settings,
        run_id=run.id,
        archive_path=None,
    )
    return _load_run_out(db, run.id)


def list_project_analysis_runs(
    *,
    db: Session,
    user: User,
    project_id: uuid.UUID,
) -> list[AnalysisRunOut]:
    """List analysis runs for a project (VIEWER+ required)."""
    project, _ = get_authorized_project(
        db=db,
        user=user,
        project_id=project_id,
        min_role=WorkspaceRole.VIEWER.value,
    )
    runs = (
        db.query(AnalysisRun)
        .options(
            selectinload(AnalysisRun.jobs),
            selectinload(AnalysisRun.detected_languages),
        )
        .filter(AnalysisRun.project_id == project.id)
        .order_by(AnalysisRun.created_at.desc())
        .all()
    )
    return [AnalysisRunOut.model_validate(r) for r in runs]


def get_analysis_run_detail(
    *,
    db: Session,
    user: User,
    run_id: uuid.UUID,
) -> AnalysisRunOut:
    """Return analysis run status, stage progress, and detected languages (VIEWER+ required)."""
    run = (
        db.query(AnalysisRun)
        .options(
            selectinload(AnalysisRun.jobs),
            selectinload(AnalysisRun.detected_languages),
        )
        .filter(AnalysisRun.id == run_id)
        .one_or_none()
    )
    if run is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="ANALYSIS_RUN_NOT_FOUND",
            message="Analysis run not found.",
        )
    get_workspace_access(
        db=db,
        user=user,
        workspace_id=run.workspace_id,
        min_role=WorkspaceRole.VIEWER.value,
    )
    return AnalysisRunOut.model_validate(run)


def list_repository_tree(
    *,
    db: Session,
    user: User,
    repo_id: uuid.UUID,
    run_id: uuid.UUID | None,
    search: str | None,
    language: str | None,
) -> list[RepositoryFileOut]:
    """Return indexed file tree for the specified or latest completed run."""
    repo = _get_authorized_repository(
        db=db,
        user=user,
        repo_id=repo_id,
        min_role=WorkspaceRole.VIEWER.value,
    )

    target_run_id = run_id
    if target_run_id is None:
        latest_run = (
            db.query(AnalysisRun)
            .filter(
                AnalysisRun.repository_id == repo.id,
                AnalysisRun.status == AnalysisRunStatus.COMPLETED.value,
            )
            .order_by(AnalysisRun.created_at.desc())
            .first()
        )
        if latest_run is None:
            return []
        target_run_id = latest_run.id

    query = db.query(RepositoryFile).filter(
        RepositoryFile.repository_id == repo.id,
        RepositoryFile.analysis_run_id == target_run_id,
    )
    if search and search.strip():
        query = query.filter(RepositoryFile.path.ilike(f"%{search.strip()}%"))
    if language and language.strip():
        query = query.filter(RepositoryFile.language == language.strip())

    files = query.order_by(RepositoryFile.path.asc()).limit(5000).all()
    return [RepositoryFileOut.model_validate(f) for f in files]


def get_repository_file_content(
    *,
    db: Session,
    user: User,
    repo_id: uuid.UUID,
    file_id: uuid.UUID,
    settings: PlatformSettings,
) -> RepositoryFileContentOut:
    """Safely read UTF-8 preview content of an indexed file from isolated snapshot storage."""
    repo = _get_authorized_repository(
        db=db,
        user=user,
        repo_id=repo_id,
        min_role=WorkspaceRole.VIEWER.value,
    )
    file_row = (
        db.query(RepositoryFile)
        .filter(RepositoryFile.id == file_id, RepositoryFile.repository_id == repo.id)
        .one_or_none()
    )
    if file_row is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="FILE_NOT_FOUND",
            message="Repository file not found.",
        )
    if file_row.is_binary:
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="BINARY_FILE_PREVIEW_UNSUPPORTED",
            message="Binary files cannot be previewed as text.",
        )

    storage_root = Path(settings.storage_root)
    run_snapshot = get_run_snapshot_dir(storage_root, file_row.analysis_run_id)
    storage = build_storage_backend(
        backend=settings.storage_backend,
        storage_root=storage_root,
        gcs_bucket_name=settings.gcs_bucket_name,
    )
    try:
        if run_snapshot.is_dir():
            local_storage = build_storage_backend(backend="local", storage_root=storage_root)
            preview_bytes, truncated = local_storage.read_snapshot_file(
                str(run_snapshot),
                file_row.path,
                max_bytes=MAX_PREVIEW_BYTES,
            )
        elif storage.backend_name == "gcs" and isinstance(storage, GCSStorageBackend):
            snapshot_uri = (
                repo.storage_ref
                if repo.storage_ref and is_gcs_uri(repo.storage_ref)
                else storage.snapshot_uri(file_row.analysis_run_id)
            )
            preview_bytes, truncated = storage.read_snapshot_file(
                snapshot_uri,
                file_row.path,
                max_bytes=MAX_PREVIEW_BYTES,
            )
        elif repo.storage_ref and is_gcs_uri(repo.storage_ref):
            raise StorageBackendError(
                "SNAPSHOT_FILE_UNAVAILABLE",
                "GCS snapshot cannot be read while STORAGE_BACKEND is local.",
            )
        else:
            fallback_root = repo.storage_ref or str(run_snapshot)
            preview_bytes, truncated = storage.read_snapshot_file(
                fallback_root,
                file_row.path,
                max_bytes=MAX_PREVIEW_BYTES,
            )
    except StorageBackendError as exc:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="SNAPSHOT_FILE_UNAVAILABLE",
            message=exc.message,
        ) from exc

    text = preview_bytes.decode("utf-8", errors="replace")

    return RepositoryFileContentOut(
        file=RepositoryFileOut.model_validate(file_row),
        content=text,
        truncated=truncated,
    )
