"""Deterministic repository ingestion pipeline shared by Celery workers and inline runner."""

from __future__ import annotations

import shutil
import uuid
from datetime import UTC, datetime
from pathlib import Path

import httpx
from analysis_core.ingestion.archive import (
    ArchiveLimits,
    ArchiveSecurityError,
    get_run_snapshot_dir,
    safe_extract_zip,
)
from analysis_core.ingestion.framework_detector import detect_frameworks
from analysis_core.ingestion.github_connector import GitHubConnector, GitHubConnectorError
from analysis_core.ingestion.indexer import index_repository
from codemind_api.models import (
    AnalysisJob,
    AnalysisJobStage,
    AnalysisRun,
    AnalysisRunStatus,
    DetectedLanguage,
    Repository,
    RepositoryBranch,
    RepositoryCommit,
    RepositoryFile,
    RepositorySourceType,
)
from codemind_api.services.audit_service import record_audit_event
from sqlalchemy.orm import Session


def _parse_iso_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def execute_ingestion_run(
    db: Session,
    *,
    run_id: uuid.UUID,
    archive_path: Path | None,
    storage_root: Path,
    limits: ArchiveLimits,
    github_token: str | None = None,
    github_transport: httpx.BaseTransport | None = None,
    celery_task_id: str | None = None,
) -> None:
    """Execute safe extraction/fetch, file indexing, and language/framework discovery."""
    run = db.get(AnalysisRun, run_id)
    if run is None:
        return

    repo = db.get(Repository, run.repository_id)
    if repo is None:
        run.status = AnalysisRunStatus.FAILED.value
        run.error_message = "Associated repository record no longer exists."
        run.completed_at = datetime.now(UTC)
        db.commit()
        return

    job = (
        db.query(AnalysisJob)
        .filter(
            AnalysisJob.analysis_run_id == run.id,
            AnalysisJob.stage == AnalysisJobStage.INGEST.value,
        )
        .one_or_none()
    )
    if job is None:
        job = AnalysisJob(
            analysis_run_id=run.id,
            stage=AnalysisJobStage.INGEST.value,
        )
        db.add(job)

    now = datetime.now(UTC)
    run.status = AnalysisRunStatus.RUNNING.value
    run.started_at = now
    job.status = "RUNNING"
    job.progress_pct = 10
    job.attempts += 1
    job.started_at = now
    if celery_task_id:
        job.celery_task_id = celery_task_id
    db.commit()

    snapshot_dir = get_run_snapshot_dir(storage_root, run.id)
    downloaded_zip: Path | None = None

    try:
        if repo.source_type == RepositorySourceType.GITHUB.value and archive_path is None:
            if not repo.remote_url:
                raise GitHubConnectorError(
                    "MISSING_REMOTE_URL", "GitHub repository URL is missing."
                )
            connector = GitHubConnector(token=github_token, transport=github_transport)
            meta = connector.fetch_repository(repo.remote_url)
            target_branch = repo.default_branch or meta.default_branch
            commit_info = connector.fetch_commit(repo.remote_url, target_branch)

            branch_row = (
                db.query(RepositoryBranch)
                .filter(
                    RepositoryBranch.repository_id == repo.id,
                    RepositoryBranch.name == target_branch,
                )
                .one_or_none()
            )
            if branch_row is None:
                branch_row = RepositoryBranch(
                    repository_id=repo.id,
                    name=target_branch,
                    is_default=True,
                    head_commit_sha=commit_info.sha,
                )
                db.add(branch_row)
                db.flush()
            else:
                branch_row.head_commit_sha = commit_info.sha

            commit_row = (
                db.query(RepositoryCommit)
                .filter(
                    RepositoryCommit.repository_id == repo.id,
                    RepositoryCommit.commit_sha == commit_info.sha,
                )
                .one_or_none()
            )
            if commit_row is None:
                commit_row = RepositoryCommit(
                    repository_id=repo.id,
                    branch_id=branch_row.id,
                    commit_sha=commit_info.sha,
                    author_name=commit_info.author_name,
                    message=commit_info.message,
                    committed_at=_parse_iso_datetime(commit_info.committed_at),
                )
                db.add(commit_row)
                db.flush()
            run.commit_id = commit_row.id
            repo.visibility = "PRIVATE" if meta.is_private else "PUBLIC"

            downloaded_zip = storage_root / "tmp" / f"{run.id}_github.zip"
            connector.download_zipball(
                repo.remote_url,
                target_branch,
                downloaded_zip,
                max_bytes=limits.max_upload_bytes,
            )
            source_zip = downloaded_zip
        else:
            if archive_path is not None:
                source_zip = archive_path
            elif repo.storage_ref and Path(repo.storage_ref).is_dir():
                source_zip = None  # Re-analyze existing extracted snapshot
            else:
                raise ArchiveSecurityError(
                    "MISSING_ARCHIVE",
                    "No repository archive or snapshot is available for ingestion.",
                )

        if source_zip is not None:
            if snapshot_dir.exists():
                shutil.rmtree(snapshot_dir, ignore_errors=True)
            safe_extract_zip(source_zip, snapshot_dir, limits=limits)
            repo.storage_ref = str(snapshot_dir.resolve())
        else:
            snapshot_dir = Path(str(repo.storage_ref))

        job.progress_pct = 50
        db.commit()

        index_result = index_repository(snapshot_dir)
        frameworks = detect_frameworks(snapshot_dir, index_result.files)

        job.progress_pct = 80
        db.commit()

        # Persist indexed files
        file_rows = [
            RepositoryFile(
                repository_id=repo.id,
                commit_id=run.commit_id,
                analysis_run_id=run.id,
                path=item.path,
                extension=item.extension,
                language=item.language,
                support_tier=item.support_tier.value,
                size_bytes=item.size_bytes,
                line_count=item.line_count,
                sha256=item.sha256,
                is_binary=item.is_binary,
                is_ignored=item.is_ignored,
                is_manifest=item.is_manifest,
            )
            for item in index_result.files
        ]
        db.add_all(file_rows)

        fw_by_ecosystem: dict[str, list[str]] = {}
        for fw in frameworks:
            if fw.ecosystem == "Python":
                fw_by_ecosystem.setdefault("Python", []).append(fw.name)
            else:
                fw_by_ecosystem.setdefault("TypeScript", []).append(fw.name)
                fw_by_ecosystem.setdefault("JavaScript", []).append(fw.name)

        lang_rows = [
            DetectedLanguage(
                analysis_run_id=run.id,
                language=agg.language,
                support_tier=agg.support_tier.value,
                file_count=agg.file_count,
                line_count=agg.line_count,
                byte_count=agg.byte_count,
                frameworks=sorted(set(fw_by_ecosystem.get(agg.language, []))),
            )
            for agg in index_result.languages
        ]
        db.add_all(lang_rows)

        finished_at = datetime.now(UTC)
        run.status = AnalysisRunStatus.COMPLETED.value
        run.completed_at = finished_at
        run.coverage_summary = {
            "total_files": index_result.total_files,
            "analyzed_files": index_result.analyzed_files,
            "ignored_directories_pruned": index_result.ignored_files,
            "total_bytes": index_result.total_bytes,
            "manifests": index_result.manifests,
            "frameworks": [
                {
                    "name": fw.name,
                    "ecosystem": fw.ecosystem,
                    "evidence": fw.evidence,
                }
                for fw in frameworks
            ],
        }
        job.status = "COMPLETED"
        job.progress_pct = 100
        job.completed_at = finished_at

        record_audit_event(
            db,
            action="REPOSITORY_INGESTED",
            resource_type="analysis_run",
            resource_id=str(run.id),
            workspace_id=run.workspace_id,
            actor_user_id=run.triggered_by,
            details={
                "repository_id": str(repo.id),
                "total_files": index_result.total_files,
                "languages": [agg.language for agg in index_result.languages],
            },
        )
        db.commit()
    except (ArchiveSecurityError, GitHubConnectorError) as exc:
        db.rollback()
        if snapshot_dir.exists() and repo.storage_ref != str(snapshot_dir.resolve()):
            shutil.rmtree(snapshot_dir, ignore_errors=True)
        failed_run = db.get(AnalysisRun, run_id)
        failed_job = (
            db.query(AnalysisJob)
            .filter(
                AnalysisJob.analysis_run_id == run_id,
                AnalysisJob.stage == AnalysisJobStage.INGEST.value,
            )
            .one_or_none()
        )
        finished_at = datetime.now(UTC)
        if failed_run is not None:
            failed_run.status = AnalysisRunStatus.FAILED.value
            failed_run.error_message = f"[{exc.code}] {exc.message}"
            failed_run.completed_at = finished_at
        if failed_job is not None:
            failed_job.status = "FAILED"
            failed_job.error_message = f"[{exc.code}] {exc.message}"
            failed_job.completed_at = finished_at
        db.commit()
        raise
    except Exception as exc:
        db.rollback()
        failed_run = db.get(AnalysisRun, run_id)
        failed_job = (
            db.query(AnalysisJob)
            .filter(
                AnalysisJob.analysis_run_id == run_id,
                AnalysisJob.stage == AnalysisJobStage.INGEST.value,
            )
            .one_or_none()
        )
        finished_at = datetime.now(UTC)
        if failed_run is not None:
            failed_run.status = AnalysisRunStatus.FAILED.value
            failed_run.error_message = f"Unexpected ingestion error: {exc}"
            failed_run.completed_at = finished_at
        if failed_job is not None:
            failed_job.status = "FAILED"
            failed_job.error_message = str(exc)
            failed_job.completed_at = finished_at
        db.commit()
        raise
    finally:
        if archive_path is not None and archive_path.exists():
            archive_path.unlink(missing_ok=True)
        if downloaded_zip is not None and downloaded_zip.exists():
            downloaded_zip.unlink(missing_ok=True)
