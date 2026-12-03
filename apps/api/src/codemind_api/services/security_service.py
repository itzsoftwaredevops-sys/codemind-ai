"""Security finding triage and technical debt query service."""

from __future__ import annotations

import uuid

from fastapi import status
from sqlalchemy.orm import Session

from codemind_api.core.dependencies import get_workspace_access
from codemind_api.core.exceptions import AppError
from codemind_api.models import (
    AnalysisRun,
    SecurityFinding,
    TechnicalDebtItem,
    User,
    WorkspaceRole,
)
from codemind_api.schemas.security import (
    ScannerCoverageOut,
    SecurityFindingOut,
    SecurityFindingStatusUpdate,
    SecurityPayloadOut,
    TechnicalDebtItemOut,
    TechnicalDebtPayloadOut,
)
from codemind_api.services.audit_service import record_audit_event

_SEVERITY_RANK = {
    "CRITICAL": 1,
    "HIGH": 2,
    "MEDIUM": 3,
    "LOW": 4,
    "INFORMATIONAL": 5,
}


def _get_authorized_run(
    *,
    db: Session,
    user: User,
    run_id: uuid.UUID,
) -> AnalysisRun:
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


def get_run_security(
    *,
    db: Session,
    user: User,
    run_id: uuid.UUID,
    severity_filter: str | None = None,
    status_filter: str | None = None,
) -> SecurityPayloadOut:
    """Return normalized security findings and transparent scanner coverage."""
    run = _get_authorized_run(db=db, user=user, run_id=run_id)
    query = db.query(SecurityFinding).filter(SecurityFinding.analysis_run_id == run.id)
    if severity_filter:
        query = query.filter(SecurityFinding.severity == severity_filter.strip().upper())
    if status_filter:
        query = query.filter(SecurityFinding.verification_status == status_filter.strip().upper())

    findings = sorted(
        query.all(),
        key=lambda f: (_SEVERITY_RANK.get(f.severity, 99), f.file_path, f.start_line),
    )

    all_for_counts = (
        db.query(SecurityFinding.severity)
        .filter(SecurityFinding.analysis_run_id == run.id)
        .all()
    )
    counts = {sev: 0 for sev in _SEVERITY_RANK}
    for (sev,) in all_for_counts:
        counts[sev] = counts.get(sev, 0) + 1

    sec_summary = run.coverage_summary.get("security_scan", {})
    raw_scanners = sec_summary.get("scanners", []) if isinstance(sec_summary, dict) else []
    scanners = [
        ScannerCoverageOut.model_validate(item)
        for item in raw_scanners
        if isinstance(item, dict)
    ]

    return SecurityPayloadOut(
        analysis_run_id=run.id,
        scanners=scanners,
        severity_counts=counts,
        findings=[SecurityFindingOut.model_validate(f) for f in findings],
    )


def update_security_finding_status(
    *,
    db: Session,
    user: User,
    finding_id: uuid.UUID,
    payload: SecurityFindingStatusUpdate,
    ip_address: str | None,
) -> SecurityFindingOut:
    """Mark a security finding as OPEN, FALSE_POSITIVE, DISMISSED, or RESOLVED (DEVELOPER+)."""
    finding = db.get(SecurityFinding, finding_id)
    if finding is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="SECURITY_FINDING_NOT_FOUND",
            message="Security finding not found.",
        )
    run = db.get(AnalysisRun, finding.analysis_run_id)
    if run is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="ANALYSIS_RUN_NOT_FOUND",
            message="Associated analysis run not found.",
        )
    get_workspace_access(
        db=db,
        user=user,
        workspace_id=run.workspace_id,
        min_role=WorkspaceRole.DEVELOPER.value,
    )

    previous_status = finding.verification_status
    finding.verification_status = payload.verification_status.value
    finding.reviewed_by = user.id

    record_audit_event(
        db,
        action="SECURITY_FINDING_STATUS_UPDATED",
        resource_type="security_finding",
        resource_id=str(finding.id),
        workspace_id=run.workspace_id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details={
            "previous_status": previous_status,
            "verification_status": finding.verification_status,
            "rule_id": finding.rule_id,
        },
    )
    db.commit()
    db.refresh(finding)
    return SecurityFindingOut.model_validate(finding)


def get_run_technical_debt(
    *,
    db: Session,
    user: User,
    run_id: uuid.UUID,
    category_filter: str | None = None,
) -> TechnicalDebtPayloadOut:
    """Return prioritized technical debt register for an analysis run."""
    run = _get_authorized_run(db=db, user=user, run_id=run_id)
    query = db.query(TechnicalDebtItem).filter(TechnicalDebtItem.analysis_run_id == run.id)
    if category_filter:
        query = query.filter(TechnicalDebtItem.category == category_filter.strip().upper())

    items = query.order_by(TechnicalDebtItem.priority_score.desc()).all()
    total_min = round(sum(item.estimated_effort_min_hrs for item in items), 2)
    total_max = round(sum(item.estimated_effort_max_hrs for item in items), 2)

    return TechnicalDebtPayloadOut(
        analysis_run_id=run.id,
        total_estimated_min_hrs=total_min,
        total_estimated_max_hrs=total_max,
        items=[TechnicalDebtItemOut.model_validate(item) for item in items],
    )
