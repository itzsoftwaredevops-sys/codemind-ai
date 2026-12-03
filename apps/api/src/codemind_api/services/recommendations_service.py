"""Backend service for Phase 7 refactoring, testing gaps, change-impact, and roadmaps."""

from __future__ import annotations

import json
import uuid

from analysis_core.recommendations.change_impact import analyze_change_impact
from analysis_core.recommendations.models import (
    RefactoringRecommendationRecord,
    TestRecommendationRecord,
)
from analysis_core.recommendations.roadmap_generator import build_modernization_roadmap
from analysis_core.security.models import TechnicalDebtRecord
from fastapi import status
from sqlalchemy.orm import Session

from codemind_api.core.dependencies import get_workspace_access
from codemind_api.core.exceptions import AppError
from codemind_api.models import (
    AnalysisRun,
    ApiEndpoint,
    ArchitectureEdge,
    ArchitectureNode,
    DatabaseRelationship,
    DocumentationRecord,
    Project,
    RefactoringRecommendation,
    RepositoryFile,
    SecurityFinding,
    TechnicalDebtItem,
    TestRecommendation,
    User,
    WorkspaceRole,
)
from codemind_api.schemas.recommendations import (
    ChangeImpactOut,
    ChangeImpactRequest,
    ImpactEdgeRefOut,
    ModernizationRoadmapOut,
    ModernizationWaveOut,
    RefactoringRecommendationOut,
    RefactoringRecommendationsPayloadOut,
    RoadmapStepItemOut,
    TestRecommendationOut,
    TestRecommendationsPayloadOut,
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


def get_refactoring_recommendations(
    *,
    db: Session,
    user: User,
    run_id: uuid.UUID,
    category: str | None = None,
) -> RefactoringRecommendationsPayloadOut:
    """List evidence-backed refactoring suggestions for an analysis run."""
    run = _get_authorized_run(db=db, user=user, run_id=run_id)
    all_rows = (
        db.query(RefactoringRecommendation)
        .filter(RefactoringRecommendation.analysis_run_id == run.id)
        .order_by(
            RefactoringRecommendation.priority_score.desc(),
            RefactoringRecommendation.start_line.asc(),
        )
        .all()
    )
    category_counts: dict[str, int] = {}
    for row in all_rows:
        category_counts[row.category] = category_counts.get(row.category, 0) + 1

    filtered = [
        row
        for row in all_rows
        if not category or row.category == category.strip().upper()
    ]
    return RefactoringRecommendationsPayloadOut(
        analysis_run_id=run.id,
        items=[
            RefactoringRecommendationOut(
                id=row.id,
                title=row.title,
                category=row.category,
                file_path=row.file_path,
                start_line=row.start_line,
                end_line=row.end_line,
                problem_statement=row.problem_statement,
                evidence=row.evidence,
                proposed_change=row.proposed_change,
                expected_benefit=row.expected_benefit,
                risks=row.risks,
                priority_score=row.priority_score,
                is_ai_generated=row.is_ai_generated,
            )
            for row in filtered
        ],
        category_counts=category_counts,
        total=len(filtered),
    )


def get_testing_recommendations(
    *,
    db: Session,
    user: User,
    run_id: uuid.UUID,
) -> TestRecommendationsPayloadOut:
    """List testing gaps and starter unit test scaffolds for an analysis run."""
    run = _get_authorized_run(db=db, user=user, run_id=run_id)
    rows = (
        db.query(TestRecommendation)
        .filter(TestRecommendation.analysis_run_id == run.id)
        .order_by(TestRecommendation.priority_score.desc(), TestRecommendation.target_file.asc())
        .all()
    )
    return TestRecommendationsPayloadOut(
        analysis_run_id=run.id,
        items=[
            TestRecommendationOut(
                id=row.id,
                target_file=row.target_file,
                target_symbol=row.target_symbol,
                reason=row.reason,
                suggested_cases=[str(x) for x in (row.suggested_cases or [])],
                scaffold_code=row.scaffold_code,
                priority_score=row.priority_score,
                is_ai_generated=row.is_ai_generated,
            )
            for row in rows
        ],
        total=len(rows),
    )


def compute_change_impact(
    *,
    db: Session,
    user: User,
    run_id: uuid.UUID,
    payload: ChangeImpactRequest,
) -> ChangeImpactOut:
    """Compute direct and transitive downstream blast radius for a repository file."""
    run = _get_authorized_run(db=db, user=user, run_id=run_id)
    target_path = payload.target_file.strip().lstrip("/")

    files = (
        db.query(RepositoryFile)
        .filter(RepositoryFile.analysis_run_id == run.id, RepositoryFile.is_binary.is_(False))
        .all()
    )
    all_paths = [f.path for f in files]
    if target_path not in set(all_paths):
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="TARGET_FILE_NOT_FOUND",
            message=f"File `{target_path}` does not exist in this analysis run.",
        )

    nodes = db.query(ArchitectureNode).filter(ArchitectureNode.analysis_run_id == run.id).all()
    node_path_by_id = {n.id: n.qualified_name for n in nodes}

    edges_raw = db.query(ArchitectureEdge).filter(ArchitectureEdge.analysis_run_id == run.id).all()
    edges_data = [
        {
            "source_file": node_path_by_id.get(e.source_node_id, ""),
            "target_file": node_path_by_id.get(e.target_node_id, ""),
            "edge_type": e.edge_type,
            "evidence_line": e.evidence_line,
            "is_inferred": e.is_inferred,
        }
        for e in edges_raw
        if e.source_node_id in node_path_by_id and e.target_node_id in node_path_by_id
    ]

    endpoints = db.query(ApiEndpoint).filter(ApiEndpoint.analysis_run_id == run.id).all()
    ep_data = [
        {
            "http_method": ep.http_method,
            "route_path": ep.route_path,
            "handler_name": ep.handler_name,
            "file_path": ep.file_path,
            "line_number": ep.line_number,
        }
        for ep in endpoints
    ]

    findings = db.query(SecurityFinding).filter(SecurityFinding.analysis_run_id == run.id).all()
    finding_data = [
        {
            "title": f.title,
            "severity": f.severity,
            "file_path": f.file_path,
            "start_line": f.start_line,
        }
        for f in findings
    ]

    res = analyze_change_impact(
        target_file=target_path,
        target_symbol=payload.target_symbol,
        edges=edges_data,
        all_files=all_paths,
        api_endpoints=ep_data,
        security_findings=finding_data,
    )
    return ChangeImpactOut(
        analysis_run_id=run.id,
        target_file=res.target_file,
        target_symbol=res.target_symbol,
        direct_dependents=res.direct_dependents,
        transitive_dependents=res.transitive_dependents,
        direct_dependencies=res.direct_dependencies,
        impact_edges=[
            ImpactEdgeRefOut(
                source_file=edge.source_file,
                target_file=edge.target_file,
                edge_type=edge.edge_type,
                evidence_line=edge.evidence_line,
                is_inferred=edge.is_inferred,
            )
            for edge in res.impact_edges
        ],
        impacted_endpoints=res.impacted_endpoints,
        related_security_findings=res.related_security_findings,
        recommended_test_targets=res.recommended_test_targets,
        impact_score=res.impact_score,
        risk_level=res.risk_level,
        analysis_basis=res.analysis_basis,
        summary=res.summary,
    )


def get_modernization_roadmap(
    *,
    db: Session,
    user: User,
    run_id: uuid.UUID,
) -> ModernizationRoadmapOut:
    """Return the persisted 4-wave modernization roadmap (computing on demand if absent)."""
    run = _get_authorized_run(db=db, user=user, run_id=run_id)
    doc = (
        db.query(DocumentationRecord)
        .filter(
            DocumentationRecord.analysis_run_id == run.id,
            DocumentationRecord.doc_type == "MODERNIZATION_ROADMAP",
        )
        .first()
    )
    if doc is not None:
        raw = json.loads(doc.content)
        return ModernizationRoadmapOut.model_validate({"analysis_run_id": run.id, **raw})

    project = db.get(Project, run.project_id)
    project_name = project.name if project else "Repository"
    ref_rows = (
        db.query(RefactoringRecommendation)
        .filter(RefactoringRecommendation.analysis_run_id == run.id)
        .all()
    )
    test_rows = (
        db.query(TestRecommendation)
        .filter(TestRecommendation.analysis_run_id == run.id)
        .all()
    )
    debt_rows = (
        db.query(TechnicalDebtItem)
        .filter(TechnicalDebtItem.analysis_run_id == run.id)
        .all()
    )
    inferred_rel_count = (
        db.query(DatabaseRelationship)
        .filter(
            DatabaseRelationship.analysis_run_id == run.id,
            DatabaseRelationship.is_declared.is_(False),
        )
        .count()
    )

    roadmap = build_modernization_roadmap(
        project_name=project_name,
        refactorings=[
            RefactoringRecommendationRecord(
                title=r.title,
                category=r.category,
                file_path=r.file_path,
                start_line=r.start_line,
                end_line=r.end_line,
                problem_statement=r.problem_statement,
                evidence=r.evidence,
                proposed_change=r.proposed_change,
                expected_benefit=r.expected_benefit,
                risks=r.risks,
                priority_score=r.priority_score,
                is_ai_generated=r.is_ai_generated,
            )
            for r in ref_rows
        ],
        test_gaps=[
            TestRecommendationRecord(
                target_file=t.target_file,
                target_symbol=t.target_symbol,
                reason=t.reason,
                suggested_cases=[str(x) for x in (t.suggested_cases or [])],
                scaffold_code=t.scaffold_code,
                priority_score=t.priority_score,
                is_ai_generated=t.is_ai_generated,
            )
            for t in test_rows
        ],
        debt_items=[
            TechnicalDebtRecord(
                category=d.category,
                title=d.title,
                priority_score=d.priority_score,
                risk_level=d.risk_level,
                file_path=d.file_path,
                evidence_ref=d.evidence_ref,
                remediation_summary=d.remediation_summary,
                estimated_effort_min_hrs=d.estimated_effort_min_hrs,
                estimated_effort_max_hrs=d.estimated_effort_max_hrs,
                is_estimate=d.is_estimate,
            )
            for d in debt_rows
        ],
        inferred_db_relationships_count=inferred_rel_count,
    )
    return ModernizationRoadmapOut(
        analysis_run_id=run.id,
        project_name=roadmap.project_name,
        summary=roadmap.summary,
        total_estimated_min_hrs=roadmap.total_estimated_min_hrs,
        total_estimated_max_hrs=roadmap.total_estimated_max_hrs,
        is_estimate=roadmap.is_estimate,
        waves=[
            ModernizationWaveOut(
                wave_number=w.wave_number,
                name=w.name,
                objective=w.objective,
                priority=w.priority,
                estimated_min_hrs=w.estimated_min_hrs,
                estimated_max_hrs=w.estimated_max_hrs,
                items=[
                    RoadmapStepItemOut(
                        item_type=i.item_type,
                        title=i.title,
                        file_path=i.file_path,
                        priority_score=i.priority_score,
                        rationale=i.rationale,
                        estimated_min_hrs=i.estimated_min_hrs,
                        estimated_max_hrs=i.estimated_max_hrs,
                        is_estimate=i.is_estimate,
                    )
                    for i in w.items
                ],
            )
            for w in roadmap.waves
        ],
        markdown=roadmap.markdown,
    )
