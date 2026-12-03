"""Phase 8 REST routes for assessment reports, snapshot comparison, and audit trails."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Query, Request, status
from fastapi.responses import Response

from codemind_api.core.dependencies import ActiveSettings, CurrentUser, DbSession
from codemind_api.schemas.common import ok
from codemind_api.schemas.reporting import ReportGenerateRequest
from codemind_api.services.reporting_service import (
    compare_project_snapshots,
    export_report_artifact,
    generate_report,
    get_report_detail,
    list_admin_audit_logs,
    list_admin_jobs,
    list_run_reports,
    list_workspace_audit_logs,
)

router = APIRouter(tags=["reporting"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get("/analysis-runs/{run_id}/reports")
def list_run_reports_route(
    run_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """List assessment reports generated for an analysis run."""
    items = list_run_reports(db=db, user=current_user, run_id=run_id)
    return ok(request, [item.model_dump(mode="json") for item in items])


@router.post("/analysis-runs/{run_id}/reports", status_code=status.HTTP_201_CREATED)
def generate_report_route(
    run_id: uuid.UUID,
    payload: ReportGenerateRequest,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
    settings: ActiveSettings,
) -> dict[str, object]:
    """Generate and persist a 13-section engineering assessment report."""
    item = generate_report(
        db=db,
        user=current_user,
        run_id=run_id,
        payload=payload,
        settings=settings,
        ip_address=_client_ip(request),
    )
    return ok(request, item.model_dump(mode="json"))


@router.get("/reports/{report_id}")
def get_report_detail_route(
    report_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Fetch full 13-section assessment report payload."""
    item = get_report_detail(db=db, user=current_user, report_id=report_id)
    return ok(request, item.model_dump(mode="json"))


@router.get("/reports/{report_id}/export")
def export_report_route(
    report_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
    format: str | None = Query(default=None),
) -> Response:
    """Download persisted assessment report as PDF, Markdown, or JSON."""
    content_bytes, media_type, filename = export_report_artifact(
        db=db,
        user=current_user,
        report_id=report_id,
        fmt=format,
    )
    return Response(
        content=content_bytes,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/projects/{project_id}/history/compare")
def compare_snapshots_route(
    project_id: uuid.UUID,
    base_run_id: uuid.UUID,
    target_run_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Compare two completed analysis snapshots inside a project."""
    data = compare_project_snapshots(
        db=db,
        user=current_user,
        project_id=project_id,
        base_run_id=base_run_id,
        target_run_id=target_run_id,
    )
    return ok(request, data.model_dump(mode="json"))


@router.get("/workspaces/{workspace_id}/audit-logs")
def workspace_audit_logs_route(
    workspace_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
    limit: int = Query(default=100, ge=1, le=500),
) -> dict[str, object]:
    """List workspace-scoped audit events (ADMIN+ required)."""
    items = list_workspace_audit_logs(
        db=db,
        user=current_user,
        workspace_id=workspace_id,
        limit=limit,
    )
    return ok(request, [item.model_dump(mode="json") for item in items])


@router.get("/admin/audit-logs")
def admin_audit_logs_route(
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
    limit: int = Query(default=100, ge=1, le=500),
) -> dict[str, object]:
    """List global system audit logs (SUPER_ADMIN only)."""
    items = list_admin_audit_logs(db=db, user=current_user, limit=limit)
    return ok(request, [item.model_dump(mode="json") for item in items])


@router.get("/admin/jobs")
def admin_jobs_route(
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
    limit: int = Query(default=100, ge=1, le=500),
) -> dict[str, object]:
    """List platform background analysis stage jobs (SUPER_ADMIN only)."""
    items = list_admin_jobs(db=db, user=current_user, limit=limit)
    return ok(request, [item.model_dump(mode="json") for item in items])
