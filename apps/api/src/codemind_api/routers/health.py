"""Health check and language capability matrix routes."""

from __future__ import annotations

from fastapi import APIRouter, Request
from sqlalchemy import text

from codemind_api.core.dependencies import DbSession
from codemind_api.schemas.common import ok

router = APIRouter(tags=["health"])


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
            "phase": "phase2",
        },
    )


@router.get("/capabilities")
def language_capabilities(request: Request) -> dict[str, object]:
    """Return language support matrix (ingestion active; AST engine activates in Phase 3)."""
    return ok(
        request,
        {
            "ingestion_active": True,
            "analysis_engine_active": False,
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
