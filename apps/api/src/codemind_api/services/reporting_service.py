"""Phase 8 service for 13-section assessment reports, snapshot diffs, and audit views."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from analysis_core.reporting import (
    build_assessment_report_data,
    compare_analysis_snapshots,
    render_assessment_markdown,
    render_assessment_pdf_bytes,
)
from fastapi import status
from sqlalchemy.orm import Session

from codemind_api.config import PlatformSettings
from codemind_api.core.dependencies import get_authorized_project, get_workspace_access
from codemind_api.core.exceptions import AppError
from codemind_api.models import (
    AiConversation,
    AnalysisJob,
    AnalysisRun,
    ApiEndpoint,
    ArchitectureEdge,
    ArchitectureNode,
    AssessmentReport,
    AuditLog,
    CodeEmbedding,
    DatabaseEntity,
    DatabaseRelationship,
    DependencyRecord,
    DetectedLanguage,
    DocumentationRecord,
    GlobalRole,
    Project,
    QualityMetric,
    RefactoringRecommendation,
    Repository,
    RepositoryFile,
    SecurityFinding,
    TechnicalDebtItem,
    TestRecommendation,
    User,
    WorkspaceRole,
)
from codemind_api.schemas.reporting import (
    AdminJobOut,
    AuditLogOut,
    ReportDetailOut,
    ReportGenerateRequest,
    ReportOut,
    SnapshotCompareOut,
)
from codemind_api.services.audit_service import record_audit_event


def _get_authorized_run(db: Session, user: User, run_id: uuid.UUID) -> AnalysisRun:
    run = db.get(AnalysisRun, run_id)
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
    return run


def assemble_run_report_payload(db: Session, run: AnalysisRun) -> dict[str, Any]:
    """Build the 13-section engineering report payload from persisted run artifacts."""
    project = db.get(Project, run.project_id)
    repo = db.get(Repository, run.repository_id)

    langs = [
        {
            "language": lang.language,
            "support_tier": lang.support_tier,
            "file_count": lang.file_count,
            "line_count": lang.line_count,
        }
        for lang in db.query(DetectedLanguage)
        .filter(DetectedLanguage.analysis_run_id == run.id)
        .all()
    ]
    nodes = [
        {"id": str(n.id), "layer": n.layer, "node_type": n.node_type}
        for n in db.query(ArchitectureNode)
        .filter(ArchitectureNode.analysis_run_id == run.id)
        .all()
    ]
    edges = [
        {"is_inferred": e.is_inferred, "edge_type": e.edge_type}
        for e in db.query(ArchitectureEdge)
        .filter(ArchitectureEdge.analysis_run_id == run.id)
        .all()
    ]
    deps = [
        {
            "name": d.name,
            "ecosystem": d.ecosystem,
            "is_unused_candidate": d.is_unused_candidate,
        }
        for d in db.query(DependencyRecord)
        .filter(DependencyRecord.analysis_run_id == run.id)
        .all()
    ]
    metrics = [
        {
            "scope": q.scope,
            "symbol_name": q.symbol_name,
            "cyclomatic_complexity": q.cyclomatic_complexity,
            "loc": q.loc,
        }
        for q in db.query(QualityMetric)
        .filter(QualityMetric.analysis_run_id == run.id)
        .all()
    ]
    findings = [
        {
            "title": f.title,
            "severity": f.severity,
            "category": f.category,
            "file_path": f.file_path,
            "start_line": f.start_line,
            "verification_status": f.verification_status,
        }
        for f in db.query(SecurityFinding)
        .filter(SecurityFinding.analysis_run_id == run.id)
        .all()
    ]
    debt = [
        {
            "title": d.title,
            "priority_score": d.priority_score,
            "risk_level": d.risk_level,
            "estimated_effort_min_hrs": d.estimated_effort_min_hrs,
            "estimated_effort_max_hrs": d.estimated_effort_max_hrs,
        }
        for d in db.query(TechnicalDebtItem)
        .filter(TechnicalDebtItem.analysis_run_id == run.id)
        .all()
    ]
    endpoints = [
        {
            "http_method": ep.http_method,
            "route_path": ep.route_path,
            "handler_name": ep.handler_name,
            "file_path": ep.file_path,
            "line_number": ep.line_number,
            "auth_detected": ep.auth_detected,
            "confidence": ep.confidence,
        }
        for ep in db.query(ApiEndpoint).filter(ApiEndpoint.analysis_run_id == run.id).all()
    ]
    entities = [
        {"table_name": e.table_name, "orm_source": e.orm_source, "file_path": e.file_path}
        for e in db.query(DatabaseEntity)
        .filter(DatabaseEntity.analysis_run_id == run.id)
        .all()
    ]
    rels = [
        {"is_declared": r.is_declared}
        for r in db.query(DatabaseRelationship)
        .filter(DatabaseRelationship.analysis_run_id == run.id)
        .all()
    ]
    refs = [
        {"title": r.title, "category": r.category, "file_path": r.file_path}
        for r in db.query(RefactoringRecommendation)
        .filter(RefactoringRecommendation.analysis_run_id == run.id)
        .order_by(RefactoringRecommendation.priority_score.desc())
        .all()
    ]
    gaps = [
        {"target_file": g.target_file, "target_symbol": g.target_symbol, "reason": g.reason}
        for g in db.query(TestRecommendation)
        .filter(TestRecommendation.analysis_run_id == run.id)
        .order_by(TestRecommendation.priority_score.desc())
        .all()
    ]

    roadmap_doc = (
        db.query(DocumentationRecord)
        .filter(
            DocumentationRecord.analysis_run_id == run.id,
            DocumentationRecord.doc_type == "MODERNIZATION_ROADMAP",
        )
        .first()
    )
    roadmap_data = json.loads(roadmap_doc.content) if roadmap_doc is not None else None
    chunks_count = (
        db.query(CodeEmbedding).filter(CodeEmbedding.analysis_run_id == run.id).count()
    )
    conv_count = (
        db.query(AiConversation)
        .filter(AiConversation.project_id == run.project_id)
        .count()
    )

    return build_assessment_report_data(
        project_name=project.name if project else "Project",
        repository_name=repo.name if repo else "Repository",
        analysis_run_id=str(run.id),
        source_type=repo.source_type if repo else "ZIP",
        default_branch=repo.default_branch if repo else "main",
        coverage_summary=run.coverage_summary or {},
        languages=langs,
        architecture_nodes=nodes,
        architecture_edges=edges,
        dependencies=deps,
        quality_metrics=metrics,
        security_findings=findings,
        technical_debt=debt,
        api_endpoints=endpoints,
        database_entities=entities,
        database_relationships=rels,
        refactoring_recommendations=refs,
        test_recommendations=gaps,
        roadmap=roadmap_data,
        ai_chunks_count=chunks_count,
        ai_conversations_count=conv_count,
    ) | {
        "run_status": run.status,
        "source_type": repo.source_type if repo else "ZIP",
        "default_branch": repo.default_branch if repo else "main",
        "scanner_coverage": list(
            (run.coverage_summary or {}).get("security_scan", {}).get("scanners") or []
        ),
    }


def _report_to_out(rep: AssessmentReport) -> ReportOut:
    summary = rep.summary_json or {}
    return ReportOut(
        id=rep.id,
        workspace_id=rep.workspace_id,
        analysis_run_id=rep.analysis_run_id,
        generated_by=rep.generated_by,
        format=rep.report_format,
        storage_ref=rep.storage_ref,
        health_verdict=str(summary.get("health_verdict", "UNKNOWN")),
        sections_count=len(list(summary.get("sections") or [])),
        created_at=rep.created_at,
    )


def _report_to_detail(rep: AssessmentReport) -> ReportDetailOut:
    base = _report_to_out(rep)
    return ReportDetailOut(**base.model_dump(), summary_json=rep.summary_json or {})


def list_run_reports(
    *, db: Session, user: User, run_id: uuid.UUID
) -> list[ReportOut]:
    """List persisted assessment reports generated for an analysis run."""
    run = _get_authorized_run(db, user, run_id)
    rows = (
        db.query(AssessmentReport)
        .filter(AssessmentReport.analysis_run_id == run.id)
        .order_by(AssessmentReport.created_at.desc())
        .all()
    )
    return [_report_to_out(row) for row in rows]


def generate_report(
    *,
    db: Session,
    user: User,
    run_id: uuid.UUID,
    payload: ReportGenerateRequest,
    settings: PlatformSettings,
    ip_address: str | None = None,
) -> ReportDetailOut:
    """Generate and persist a 13-section report in WEB, MARKDOWN, or PDF format."""
    run = _get_authorized_run(db, user, run_id)
    report_data = assemble_run_report_payload(db, run)

    storage_ref: str | None = None
    reports_dir = Path(settings.storage_root).resolve() / "reports" / str(run.id)
    if payload.format in {"MARKDOWN", "PDF"}:
        reports_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
        ext = "md" if payload.format == "MARKDOWN" else "pdf"
        file_path = reports_dir / f"assessment-{stamp}-{uuid.uuid4().hex[:8]}.{ext}"
        if payload.format == "MARKDOWN":
            file_path.write_text(render_assessment_markdown(report_data), encoding="utf-8")
        else:
            file_path.write_bytes(render_assessment_pdf_bytes(report_data))
        storage_ref = str(file_path)

    row = AssessmentReport(
        workspace_id=run.workspace_id,
        analysis_run_id=run.id,
        generated_by=user.id,
        report_format=payload.format,
        storage_ref=storage_ref,
        summary_json=report_data,
    )
    db.add(row)
    db.flush()

    record_audit_event(
        db,
        action="REPORT_GENERATED",
        resource_type="report",
        resource_id=str(row.id),
        workspace_id=run.workspace_id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details={"analysis_run_id": str(run.id), "format": payload.format},
    )
    db.commit()
    db.refresh(row)
    return _report_to_detail(row)


def get_report_detail(
    *, db: Session, user: User, report_id: uuid.UUID
) -> ReportDetailOut:
    """Retrieve a full persisted 13-section assessment report."""
    rep = db.get(AssessmentReport, report_id)
    if rep is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="REPORT_NOT_FOUND",
            message="Assessment report not found.",
        )
    get_workspace_access(
        db=db,
        user=user,
        workspace_id=rep.workspace_id,
        min_role=WorkspaceRole.VIEWER.value,
    )
    return _report_to_detail(rep)


def export_report_artifact(
    *,
    db: Session,
    user: User,
    report_id: uuid.UUID,
    fmt: str | None = None,
) -> tuple[bytes, str, str]:
    """Return `(content_bytes, media_type, filename)` for a persisted assessment report."""
    rep = db.get(AssessmentReport, report_id)
    if rep is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="REPORT_NOT_FOUND",
            message="Assessment report not found.",
        )
    get_workspace_access(
        db=db,
        user=user,
        workspace_id=rep.workspace_id,
        min_role=WorkspaceRole.VIEWER.value,
    )

    chosen = (fmt or rep.report_format or "MARKDOWN").strip().upper()
    slug = str(rep.id)[:8]
    if chosen == "PDF":
        if rep.report_format == "PDF" and rep.storage_ref and Path(rep.storage_ref).is_file():
            content_bytes = Path(rep.storage_ref).read_bytes()
        else:
            content_bytes = render_assessment_pdf_bytes(rep.summary_json)
        return content_bytes, "application/pdf", f"codemind-assessment-{slug}.pdf"

    if chosen in {"MARKDOWN", "MD"}:
        if rep.report_format == "MARKDOWN" and rep.storage_ref and Path(rep.storage_ref).is_file():
            md_bytes = Path(rep.storage_ref).read_bytes()
        else:
            md_bytes = render_assessment_markdown(rep.summary_json).encode("utf-8")
        return md_bytes, "text/markdown; charset=utf-8", f"codemind-assessment-{slug}.md"

    return (
        json.dumps(rep.summary_json, indent=2).encode("utf-8"),
        "application/json",
        f"codemind-assessment-{slug}.json",
    )


def compare_project_snapshots(
    *,
    db: Session,
    user: User,
    project_id: uuid.UUID,
    base_run_id: uuid.UUID,
    target_run_id: uuid.UUID,
) -> SnapshotCompareOut:
    """Compare two analysis snapshots belonging to the same authorized project."""
    project, _ = get_authorized_project(
        db=db, user=user, project_id=project_id, min_role=WorkspaceRole.VIEWER.value
    )
    base_run = db.get(AnalysisRun, base_run_id)
    target_run = db.get(AnalysisRun, target_run_id)
    if (
        base_run is None
        or target_run is None
        or base_run.project_id != project.id
        or target_run.project_id != project.id
    ):
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="ANALYSIS_RUN_NOT_FOUND",
            message="Both base and target analysis runs must belong to this project.",
        )

    def _run_files(rid: uuid.UUID) -> list[dict[str, Any]]:
        return [
            {"path": f.path, "sha256": f.sha256}
            for f in db.query(RepositoryFile)
            .filter(RepositoryFile.analysis_run_id == rid, RepositoryFile.is_binary.is_(False))
            .all()
        ]

    def _run_findings(rid: uuid.UUID) -> list[dict[str, Any]]:
        return [
            {
                "fingerprint": f.fingerprint,
                "title": f.title,
                "severity": f.severity,
                "file_path": f.file_path,
                "detection_source": f.detection_source,
            }
            for f in db.query(SecurityFinding)
            .filter(SecurityFinding.analysis_run_id == rid)
            .all()
        ]

    def _run_deps(rid: uuid.UUID) -> list[dict[str, Any]]:
        return [
            {"ecosystem": d.ecosystem, "name": d.name}
            for d in db.query(DependencyRecord)
            .filter(DependencyRecord.analysis_run_id == rid)
            .all()
        ]

    diff = compare_analysis_snapshots(
        base_run={"id": str(base_run.id), "coverage_summary": base_run.coverage_summary},
        target_run={"id": str(target_run.id), "coverage_summary": target_run.coverage_summary},
        base_files=_run_files(base_run.id),
        target_files=_run_files(target_run.id),
        base_findings=_run_findings(base_run.id),
        target_findings=_run_findings(target_run.id),
        base_dependencies=_run_deps(base_run.id),
        target_dependencies=_run_deps(target_run.id),
    )
    return SnapshotCompareOut.model_validate(diff)


def list_workspace_audit_logs(
    *,
    db: Session,
    user: User,
    workspace_id: uuid.UUID,
    limit: int = 100,
) -> list[AuditLogOut]:
    """List security and lifecycle audit logs scoped to a workspace (ADMIN+ required)."""
    get_workspace_access(
        db=db,
        user=user,
        workspace_id=workspace_id,
        min_role=WorkspaceRole.ADMIN.value,
    )
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.workspace_id == workspace_id)
        .order_by(AuditLog.created_at.desc())
        .limit(max(1, min(limit, 500)))
        .all()
    )
    return [
        AuditLogOut(
            id=r.id,
            workspace_id=r.workspace_id,
            actor_user_id=r.actor_user_id,
            action=r.action,
            resource_type=r.resource_type,
            resource_id=r.resource_id,
            ip_address=r.ip_address,
            details=r.details or {},
            created_at=r.created_at,
        )
        for r in rows
    ]


def _require_super_admin(user: User) -> None:
    if user.global_role != GlobalRole.SUPER_ADMIN.value:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="SUPER_ADMIN_REQUIRED",
            message="Global SUPER_ADMIN privileges are required.",
        )


def list_admin_audit_logs(*, db: Session, user: User, limit: int = 100) -> list[AuditLogOut]:
    """List global system audit events (SUPER_ADMIN only)."""
    _require_super_admin(user)
    rows = (
        db.query(AuditLog)
        .order_by(AuditLog.created_at.desc())
        .limit(max(1, min(limit, 500)))
        .all()
    )
    return [
        AuditLogOut(
            id=r.id,
            workspace_id=r.workspace_id,
            actor_user_id=r.actor_user_id,
            action=r.action,
            resource_type=r.resource_type,
            resource_id=r.resource_id,
            ip_address=r.ip_address,
            details=r.details or {},
            created_at=r.created_at,
        )
        for r in rows
    ]


def list_admin_jobs(*, db: Session, user: User, limit: int = 100) -> list[AdminJobOut]:
    """List recent background analysis stage executions (SUPER_ADMIN only)."""
    _require_super_admin(user)
    rows = (
        db.query(AnalysisJob)
        .order_by(AnalysisJob.started_at.desc())
        .limit(max(1, min(limit, 500)))
        .all()
    )
    return [
        AdminJobOut(
            id=j.id,
            analysis_run_id=j.analysis_run_id,
            stage=j.stage,
            status=j.status,
            progress_pct=j.progress_pct,
            attempts=j.attempts,
            error_message=j.error_message,
            started_at=j.started_at,
            completed_at=j.completed_at,
        )
        for j in rows
    ]
