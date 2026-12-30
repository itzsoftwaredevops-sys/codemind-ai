"""Health check, readiness probes, and language capability matrix routes."""

from __future__ import annotations

import socket
from urllib.parse import urlparse

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy import text

from codemind_api.core.dependencies import ActiveSettings, DbSession
from codemind_api.schemas.common import ok

router = APIRouter(tags=["health"])


def _check_redis_tcp(redis_url: str) -> bool:
    parsed = urlparse(redis_url)
    host = parsed.hostname or "localhost"
    port = parsed.port or 6379
    try:
        with socket.create_connection((host, port), timeout=0.5):
            return True
    except OSError:
        return False


@router.get("/health")
def health_check(request: Request, db: DbSession) -> dict[str, object]:
    """Verify API service and active database connectivity."""
    db_status = "ok"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "unavailable"

    return ok(
        request,
        {
            "service": "codemind-api",
            "status": "healthy" if db_status == "ok" else "degraded",
            "database": db_status,
            "phase": "phase9",
        },
    )


@router.get("/ready")
def readiness_check(
    request: Request,
    db: DbSession,
    settings: ActiveSettings,
) -> JSONResponse:
    """Verify production readiness of DB, required Celery broker, and storage config."""
    db_status = "ok"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "unavailable"

    dispatch_mode = settings.job_dispatch_mode.strip().lower()
    redis_reachable = _check_redis_tcp(settings.redis_url)
    if redis_reachable:
        redis_status = "ok"
    elif dispatch_mode == "celery":
        redis_status = "unavailable"
    else:
        redis_status = "optional_unavailable"

    storage_backend = settings.storage_backend.strip().lower()
    if storage_backend == "gcs":
        storage_status = "ok" if settings.gcs_bucket_name.strip() else "unconfigured"
    elif storage_backend == "local":
        storage_status = "ok"
    else:
        storage_status = "invalid"

    is_ready = (
        db_status == "ok"
        and storage_status == "ok"
        and redis_status != "unavailable"
    )
    payload = ok(
        request,
        {
            "service": "codemind-api",
            "status": "ready" if is_ready else "not_ready",
            "checks": {
                "database": db_status,
                "redis": redis_status,
                "storage": storage_status,
            },
        },
    )
    return JSONResponse(
        status_code=status.HTTP_200_OK if is_ready else status.HTTP_503_SERVICE_UNAVAILABLE,
        content=payload,
    )


@router.get("/capabilities")
def language_capabilities(request: Request, settings: ActiveSettings) -> dict[str, object]:
    """Return language support matrix and registration access policy (non-sensitive)."""
    return ok(
        request,
        {
            "ingestion_active": True,
            "analysis_engine_active": True,
            "invite_only_registration": settings.invite_only_registration,
            "planned_initial_languages": [
                {"language": "Python", "support_tier": "FULL"},
                {"language": "TypeScript", "support_tier": "FULL"},
                {"language": "JavaScript", "support_tier": "FULL"},
            ],
            "extensible_languages": [
                "Java",
                "Go",
                "PHP",
                "C",
                "C++",
                "C#",
                "Rust",
                "Solidity",
                "Kotlin",
            ],
        },
    )
