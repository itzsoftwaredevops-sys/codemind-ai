"""Celery task definitions for asynchronous repository ingestion and analysis."""

from __future__ import annotations

import logging
import uuid
from pathlib import Path

from analysis_core.ingestion.archive import ArchiveLimits, ArchiveSecurityError
from analysis_core.ingestion.github_connector import GitHubConnectorError
from analysis_core.ingestion.storage import StorageBackendError, build_storage_backend, is_gcs_uri
from celery import Task
from codemind_api.config import get_settings
from codemind_api.database import get_session_factory

from codemind_worker.celery_app import celery_app
from codemind_worker.ingestion_pipeline import execute_ingestion_run

logger = logging.getLogger(__name__)


@celery_app.task(  # type: ignore[untyped-decorator]
    bind=True,
    name="codemind.ingest_repository",
    max_retries=3,
    default_retry_delay=15,
)
def ingest_repository_task(
    self: Task,
    *,
    analysis_run_id: str,
    archive_path: str | None = None,
    github_token: str | None = None,
) -> dict[str, str]:
    """Execute repository ingestion inside a Celery worker with retry and failure tracking."""
    settings = get_settings()
    limits = ArchiveLimits(
        max_upload_bytes=settings.max_upload_size_mb * 1024 * 1024,
        max_extracted_bytes=settings.max_extracted_size_mb * 1024 * 1024,
        max_files=settings.max_archive_files,
    )
    archive_ref: Path | str | None = (
        archive_path
        if (archive_path and is_gcs_uri(archive_path))
        else (Path(archive_path) if archive_path else None)
    )
    will_retry = False
    db = get_session_factory()()
    try:
        execute_ingestion_run(
            db,
            run_id=uuid.UUID(analysis_run_id),
            archive_path=archive_ref,
            storage_root=Path(settings.storage_root),
            limits=limits,
            storage_backend=settings.storage_backend,
            gcs_bucket_name=settings.gcs_bucket_name,
            github_token=github_token,
            celery_task_id=str(self.request.id) if self.request.id else None,
            cleanup_archive=False,
        )
        return {"analysis_run_id": analysis_run_id, "status": "COMPLETED"}
    except (ArchiveSecurityError, GitHubConnectorError, StorageBackendError) as exc:
        logger.warning("Permanent ingestion failure for run %s: %s", analysis_run_id, exc.code)
        return {"analysis_run_id": analysis_run_id, "status": "FAILED", "error": exc.code}
    except Exception as exc:
        logger.exception("Transient worker failure for run %s", analysis_run_id)
        if self.request.retries < self.max_retries:
            will_retry = True
            raise self.retry(exc=exc) from exc
        return {"analysis_run_id": analysis_run_id, "status": "FAILED"}
    finally:
        db.close()
        if not will_retry and archive_path:
            if is_gcs_uri(archive_path):
                storage = build_storage_backend(
                    backend=settings.storage_backend,
                    storage_root=Path(settings.storage_root),
                    gcs_bucket_name=settings.gcs_bucket_name,
                )
                storage.delete_object(archive_path)
            else:
                Path(archive_path).unlink(missing_ok=True)
