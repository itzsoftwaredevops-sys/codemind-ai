"""Query service for Phase 3 static analysis results (dependencies, quality, architecture)."""

from __future__ import annotations

import uuid

from fastapi import status
from sqlalchemy.orm import Session

from codemind_api.core.dependencies import get_workspace_access
from codemind_api.core.exceptions import AppError
from codemind_api.models import (
    AnalysisRun,
    ArchitectureEdge,
    ArchitectureNode,
    DependencyRecord,
    QualityMetric,
    User,
    WorkspaceRole,
)
from codemind_api.schemas.analysis import (
    ArchitectureEdgeOut,
    ArchitectureNodeOut,
    CouplingHotspotOut,
    DependenciesPayloadOut,
    DependencyOut,
    QualityMetricOut,
    QualityPayloadOut,
)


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


def get_run_dependencies(
    *,
    db: Session,
    user: User,
    run_id: uuid.UUID,
) -> DependenciesPayloadOut:
    """Return declared dependencies, internal graph nodes/edges, cycles, and coupling."""
    run = _get_authorized_run(db=db, user=user, run_id=run_id)
    deps = (
        db.query(DependencyRecord)
        .filter(DependencyRecord.analysis_run_id == run.id)
        .order_by(DependencyRecord.ecosystem.asc(), DependencyRecord.name.asc())
        .all()
    )
    nodes = (
        db.query(ArchitectureNode)
        .filter(ArchitectureNode.analysis_run_id == run.id)
        .order_by(ArchitectureNode.qualified_name.asc())
        .all()
    )
    edges = (
        db.query(ArchitectureEdge)
        .filter(ArchitectureEdge.analysis_run_id == run.id)
        .order_by(ArchitectureEdge.evidence_file.asc(), ArchitectureEdge.evidence_line.asc())
        .all()
    )
    static_summary = run.coverage_summary.get("static_analysis", {})
    if not isinstance(static_summary, dict):
        static_summary = {}

    raw_cycles = static_summary.get("circular_dependencies", [])
    cycles = raw_cycles if isinstance(raw_cycles, list) else []
    max_depth = int(static_summary.get("max_dependency_depth", 0) or 0)
    raw_hotspots = static_summary.get("coupling_hotspots", [])
    hotspots = [
        CouplingHotspotOut.model_validate(item)
        for item in raw_hotspots
        if isinstance(item, dict)
    ]

    return DependenciesPayloadOut(
        analysis_run_id=run.id,
        declared_dependencies=[DependencyOut.model_validate(d) for d in deps],
        nodes=[ArchitectureNodeOut.model_validate(n) for n in nodes],
        edges=[ArchitectureEdgeOut.model_validate(e) for e in edges],
        circular_dependencies=cycles,
        max_dependency_depth=max_depth,
        coupling_hotspots=hotspots,
    )


def get_run_quality(
    *,
    db: Session,
    user: User,
    run_id: uuid.UUID,
) -> QualityPayloadOut:
    """Return measured file/function metrics, heuristic maintainability, and duplications."""
    run = _get_authorized_run(db=db, user=user, run_id=run_id)
    metrics = (
        db.query(QualityMetric)
        .filter(QualityMetric.analysis_run_id == run.id)
        .all()
    )

    repo_metric = next(
        (QualityMetricOut.model_validate(m) for m in metrics if m.scope == "REPO"),
        None,
    )
    file_metrics = sorted(
        (QualityMetricOut.model_validate(m) for m in metrics if m.scope == "FILE"),
        key=lambda item: (-item.cyclomatic_complexity, -item.loc),
    )
    function_hotspots = sorted(
        (QualityMetricOut.model_validate(m) for m in metrics if m.scope == "FUNCTION"),
        key=lambda item: (-item.cyclomatic_complexity, -item.loc),
    )[:100]

    static_summary = run.coverage_summary.get("static_analysis", {})
    if not isinstance(static_summary, dict):
        static_summary = {}
    raw_dups = static_summary.get("duplication_blocks", [])
    dups = [item for item in raw_dups if isinstance(item, dict)]

    return QualityPayloadOut(
        analysis_run_id=run.id,
        summary=static_summary,
        repo_metric=repo_metric,
        file_metrics=file_metrics,
        function_hotspots=function_hotspots,
        duplication_blocks=dups,
    )
