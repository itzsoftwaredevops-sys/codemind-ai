"""Deterministic repository ingestion pipeline shared by Celery workers and inline runner."""

from __future__ import annotations

import json
import shutil
import uuid
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from ai_core.embeddings import chunk_repository_files, embed_text_deterministic
from analysis_core.ingestion.archive import (
    ArchiveLimits,
    ArchiveSecurityError,
    get_run_snapshot_dir,
    safe_extract_zip,
)
from analysis_core.ingestion.framework_detector import detect_frameworks
from analysis_core.ingestion.github_connector import GitHubConnector, GitHubConnectorError
from analysis_core.ingestion.indexer import index_repository
from analysis_core.ingestion.storage import (
    StorageBackendError,
    build_storage_backend,
    is_gcs_uri,
)
from analysis_core.intelligence.api_extractor import (
    build_markdown_api_docs,
    build_openapi_spec,
    extract_api_endpoints,
)
from analysis_core.intelligence.db_extractor import entity_to_dict, extract_database_schema
from analysis_core.recommendations import (
    build_modernization_roadmap,
    generate_refactoring_recommendations,
    generate_testing_recommendations,
)
from analysis_core.security.pipeline import run_security_and_debt_analysis
from analysis_core.security.redaction import redact_sensitive_snippet
from analysis_core.static_analysis.pipeline import run_static_analysis
from codemind_api.models import (
    AnalysisJob,
    AnalysisJobStage,
    AnalysisRun,
    AnalysisRunStatus,
    ApiEndpoint,
    ArchitectureEdge,
    ArchitectureNode,
    AssessmentReport,
    CodeEmbedding,
    DatabaseEntity,
    DatabaseRelationship,
    DependencyRecord,
    DetectedLanguage,
    DocumentationRecord,
    QualityMetric,
    RefactoringRecommendation,
    Repository,
    RepositoryBranch,
    RepositoryCommit,
    RepositoryFile,
    RepositorySourceType,
    SecurityFinding,
    TechnicalDebtItem,
    TestRecommendation,
)
from codemind_api.services.audit_service import record_audit_event
from codemind_api.services.reporting_service import assemble_run_report_payload
from sqlalchemy.orm import Session


def _parse_iso_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _reset_run_artifacts(db: Session, run_id: uuid.UUID) -> None:
    """Delete partial or prior stage artifacts for an analysis run so retries are idempotent."""
    run_scoped_models = (
        AssessmentReport,
        DocumentationRecord,
        TestRecommendation,
        RefactoringRecommendation,
        CodeEmbedding,
        DatabaseRelationship,
        DatabaseEntity,
        ApiEndpoint,
        TechnicalDebtItem,
        SecurityFinding,
        QualityMetric,
        DependencyRecord,
        ArchitectureEdge,
        ArchitectureNode,
        DetectedLanguage,
        RepositoryFile,
    )
    for model in run_scoped_models:
        db.query(model).filter(model.analysis_run_id == run_id).delete(synchronize_session=False)

    db.query(AnalysisJob).filter(
        AnalysisJob.analysis_run_id == run_id,
        AnalysisJob.stage != AnalysisJobStage.INGEST.value,
    ).delete(synchronize_session=False)


def _start_stage_job(
    db: Session,
    *,
    run_id: uuid.UUID,
    stage: AnalysisJobStage,
    celery_task_id: str | None,
) -> AnalysisJob:
    """Create and persist a RUNNING AnalysisJob row for a pipeline stage."""
    job = AnalysisJob(
        analysis_run_id=run_id,
        celery_task_id=celery_task_id,
        stage=stage.value,
        status="RUNNING",
        progress_pct=15,
        attempts=1,
        started_at=datetime.now(UTC),
    )
    db.add(job)
    db.commit()
    return job


def _mark_stage_failed(
    db: Session,
    *,
    run_id: uuid.UUID,
    stage: str,
    run_error: str,
    job_error: str,
) -> None:
    """Record failure metadata accurately on the run and exact failing pipeline stage."""
    failed_run = db.get(AnalysisRun, run_id)
    failed_job = (
        db.query(AnalysisJob)
        .filter(
            AnalysisJob.analysis_run_id == run_id,
            AnalysisJob.stage == stage,
        )
        .order_by(AnalysisJob.started_at.desc())
        .first()
    )
    finished_at = datetime.now(UTC)
    if failed_run is not None:
        failed_run.status = AnalysisRunStatus.FAILED.value
        failed_run.error_message = run_error
        failed_run.completed_at = finished_at
    if failed_job is not None:
        failed_job.status = "FAILED"
        failed_job.error_message = job_error
        failed_job.completed_at = finished_at
    db.commit()


def execute_ingestion_run(
    db: Session,
    *,
    run_id: uuid.UUID,
    archive_path: Path | str | None,
    storage_root: Path,
    limits: ArchiveLimits,
    storage_backend: str = "local",
    gcs_bucket_name: str = "",
    gcs_client: Any | None = None,
    github_token: str | None = None,
    github_transport: httpx.BaseTransport | None = None,
    celery_task_id: str | None = None,
    cleanup_archive: bool = True,
) -> None:
    """Execute safe extraction/fetch, file indexing, and language/framework discovery."""
    storage = build_storage_backend(
        backend=storage_backend,
        storage_root=storage_root,
        gcs_bucket_name=gcs_bucket_name,
        gcs_client=gcs_client,
    )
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

    _reset_run_artifacts(db, run.id)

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
    run.completed_at = None
    run.error_message = None
    run.coverage_summary = {}
    job.status = "RUNNING"
    job.progress_pct = 10
    job.attempts += 1
    job.started_at = now
    job.completed_at = None
    job.error_message = None
    if celery_task_id:
        job.celery_task_id = celery_task_id
    db.commit()

    snapshot_dir = get_run_snapshot_dir(storage_root, run.id)
    downloaded_zip: Path | None = None
    current_stage = AnalysisJobStage.INGEST.value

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
            archive_str = str(archive_path) if archive_path is not None else None
            if archive_str and is_gcs_uri(archive_str):
                downloaded_zip = storage_root / "tmp" / f"{run.id}_staged.zip"
                source_zip = storage.fetch_archive(archive_str, downloaded_zip)
            elif archive_path is not None and Path(archive_path).is_file():
                source_zip = Path(archive_path)
            elif repo.storage_ref and is_gcs_uri(repo.storage_ref):
                storage.materialize_snapshot(repo.storage_ref, snapshot_dir)
                source_zip = None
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
            repo.storage_ref = storage.publish_snapshot(snapshot_dir, run.id)
        elif not (repo.storage_ref and is_gcs_uri(repo.storage_ref)):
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
        db.flush()
        file_id_by_path = {row.path: row.id for row in file_rows}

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

        job.status = "COMPLETED"
        job.progress_pct = 100
        job.completed_at = datetime.now(UTC)

        # Phase 3: Static Analysis Stage (PARSE)
        current_stage = AnalysisJobStage.PARSE.value
        parse_job = _start_stage_job(
            db, run_id=run.id, stage=AnalysisJobStage.PARSE, celery_task_id=celery_task_id
        )

        static_res = run_static_analysis(
            repo_root=snapshot_dir,
            indexed_files=index_result.files,
        )

        arch_node_rows: list[ArchitectureNode] = []
        for node in static_res.architecture_nodes:
            arch_node_rows.append(
                ArchitectureNode(
                    analysis_run_id=run.id,
                    file_id=file_id_by_path.get(node.file_path),
                    node_type=node.node_type,
                    name=node.name,
                    qualified_name=node.qualified_name,
                    layer=node.layer,
                    evidence_source=node.evidence_source,
                    node_metadata=node.metadata,
                )
            )
        db.add_all(arch_node_rows)
        db.flush()
        node_id_by_path = {row.qualified_name: row.id for row in arch_node_rows}

        arch_edge_rows: list[ArchitectureEdge] = []
        for edge in static_res.architecture_edges:
            src_id = node_id_by_path.get(edge.source_file)
            tgt_id = node_id_by_path.get(edge.target_file)
            if src_id is not None and tgt_id is not None:
                arch_edge_rows.append(
                    ArchitectureEdge(
                        analysis_run_id=run.id,
                        source_node_id=src_id,
                        target_node_id=tgt_id,
                        edge_type=edge.edge_type,
                        evidence_file=edge.evidence_file,
                        evidence_line=edge.evidence_line,
                        is_inferred=edge.is_inferred,
                        confidence=edge.confidence,
                    )
                )
        db.add_all(arch_edge_rows)

        dep_rows = [
            DependencyRecord(
                analysis_run_id=run.id,
                ecosystem=dep.ecosystem,
                name=dep.name,
                version_spec=dep.version_spec,
                dependency_type=dep.dependency_type,
                manifest_path=dep.manifest_path,
                is_unused_candidate=dep.is_unused_candidate,
            )
            for dep in static_res.dependency_analysis.declared_dependencies
        ]
        db.add_all(dep_rows)

        metric_rows = [
            QualityMetric(
                analysis_run_id=run.id,
                file_id=file_id_by_path.get(m.file_path) if m.file_path else None,
                scope=m.scope,
                symbol_name=m.symbol_name,
                loc=m.loc,
                cyclomatic_complexity=m.cyclomatic_complexity,
                max_nesting=m.max_nesting,
                duplication_pct=m.duplication_pct,
                maintainability_score=m.maintainability_score,
                metric_kind=m.metric_kind,
                details=m.details,
            )
            for m in static_res.quality_analysis.records
        ]
        db.add_all(metric_rows)

        parse_finished = datetime.now(UTC)
        parse_job.status = "COMPLETED"
        parse_job.progress_pct = 100
        parse_job.completed_at = parse_finished

        # Phase 4: Security & Technical Debt Stage (SECURITY)
        current_stage = AnalysisJobStage.SECURITY.value
        sec_job = _start_stage_job(
            db, run_id=run.id, stage=AnalysisJobStage.SECURITY, celery_task_id=celery_task_id
        )

        sec_res = run_security_and_debt_analysis(
            repo_root=snapshot_dir,
            indexed_files=index_result.files,
            static_result=static_res,
        )

        if sec_res.vulnerable_packages:
            for dep_row in dep_rows:
                if dep_row.name.lower() in sec_res.vulnerable_packages:
                    dep_row.is_outdated = True

        finding_rows = [
            SecurityFinding(
                analysis_run_id=run.id,
                rule_id=f.rule_id,
                title=f.title,
                severity=f.severity.value,
                confidence=f.confidence.value,
                category=f.category,
                file_path=f.file_path,
                start_line=f.start_line,
                end_line=f.end_line,
                evidence_snippet_redacted=f.evidence_snippet_redacted,
                detection_source=f.detection_source.value,
                explanation=f.explanation,
                remediation=f.remediation,
                verification_status="OPEN",
                fingerprint=f.fingerprint,
            )
            for f in sec_res.findings
        ]
        db.add_all(finding_rows)

        debt_rows = [
            TechnicalDebtItem(
                analysis_run_id=run.id,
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
            for d in sec_res.debt_items
        ]
        db.add_all(debt_rows)

        sec_finished = datetime.now(UTC)
        sec_job.status = "COMPLETED"
        sec_job.progress_pct = 100
        sec_job.completed_at = sec_finished

        # Phase 5: API & Database Schema Intelligence Stage (API_DB)
        current_stage = AnalysisJobStage.API_DB.value
        api_db_job = _start_stage_job(
            db, run_id=run.id, stage=AnalysisJobStage.API_DB, celery_task_id=celery_task_id
        )

        api_endpoints = extract_api_endpoints(
            repo_root=snapshot_dir,
            indexed_files=index_result.files,
        )
        endpoint_rows = [
            ApiEndpoint(
                analysis_run_id=run.id,
                http_method=ep.http_method,
                route_path=ep.route_path,
                handler_name=ep.handler_name,
                file_path=ep.file_path,
                line_number=ep.line_number,
                request_schema=ep.request_schema,
                response_schema=ep.response_schema,
                auth_detected=ep.auth_detected,
                confidence=ep.confidence,
                extraction_source=ep.extraction_source,
            )
            for ep in api_endpoints
        ]
        db.add_all(endpoint_rows)

        openapi_doc = DocumentationRecord(
            analysis_run_id=run.id,
            doc_type="OPENAPI",
            content=json.dumps(build_openapi_spec(repo.name, api_endpoints), indent=2),
        )
        md_doc = DocumentationRecord(
            analysis_run_id=run.id,
            doc_type="MARKDOWN_API",
            content=build_markdown_api_docs(repo.name, api_endpoints),
        )
        db.add_all([openapi_doc, md_doc])

        schema_res = extract_database_schema(
            repo_root=snapshot_dir,
            indexed_files=index_result.files,
        )
        entity_rows: list[DatabaseEntity] = []
        for ent in schema_res.entities:
            entity_rows.append(
                DatabaseEntity(
                    analysis_run_id=run.id,
                    table_name=ent.table_name,
                    orm_source=ent.orm_source,
                    file_path=ent.file_path,
                    fields=entity_to_dict(ent),
                    indexes=ent.indexes,
                )
            )
        db.add_all(entity_rows)
        db.flush()
        entity_by_table = {row.table_name.lower(): row.id for row in entity_rows}

        rel_rows: list[DatabaseRelationship] = []
        for rel in schema_res.relationships:
            src_id = entity_by_table.get(rel.source_table.lower())
            tgt_id = entity_by_table.get(rel.target_table.lower())
            if src_id is not None and tgt_id is not None:
                rel_rows.append(
                    DatabaseRelationship(
                        analysis_run_id=run.id,
                        source_entity_id=src_id,
                        target_entity_id=tgt_id,
                        relationship_type=rel.relationship_type,
                        is_declared=rel.is_declared,
                        evidence_detail=rel.evidence_detail,
                    )
                )
        db.add_all(rel_rows)

        api_db_finished = datetime.now(UTC)
        api_db_job.status = "COMPLETED"
        api_db_job.progress_pct = 100
        api_db_job.completed_at = api_db_finished

        # Phase 6: Code Chunking & Embedding Indexing Stage (EMBED)
        current_stage = AnalysisJobStage.EMBED.value
        embed_job = _start_stage_job(
            db, run_id=run.id, stage=AnalysisJobStage.EMBED, celery_task_id=celery_task_id
        )

        symbols_by_file: dict[str, list[tuple[str, int, int]]] = {}
        for parse_res in static_res.parse_results:
            if parse_res.symbols:
                symbols_by_file[parse_res.file_path] = [
                    (sym.qualified_name, sym.start_line, sym.end_line)
                    for sym in parse_res.symbols
                ]

        chunks = chunk_repository_files(
            repo_root=snapshot_dir,
            indexed_files=index_result.files,
            symbols_by_file=symbols_by_file,
            redactor=lambda txt: redact_sensitive_snippet(txt, max_length=2500),
        )
        embedding_rows = [
            CodeEmbedding(
                workspace_id=run.workspace_id,
                analysis_run_id=run.id,
                file_path=chunk.file_path,
                start_line=chunk.start_line,
                end_line=chunk.end_line,
                symbol_name=chunk.symbol_name,
                chunk_text_hash=chunk.chunk_text_hash,
                embedding=embed_text_deterministic(chunk.chunk_text),
                chunk_metadata=chunk.metadata,
            )
            for chunk in chunks
        ]
        db.add_all(embedding_rows)

        finished_at = datetime.now(UTC)
        embed_job.status = "COMPLETED"
        embed_job.progress_pct = 100
        embed_job.completed_at = finished_at

        # Phase 7: Engineering Recommendations, Testing Gaps & Modernization Roadmap
        refactoring_recs = generate_refactoring_recommendations(
            static_result=static_res,
            security_findings=sec_res.findings,
        )
        refactoring_rows = [
            RefactoringRecommendation(
                analysis_run_id=run.id,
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
            for r in refactoring_recs
        ]
        db.add_all(refactoring_rows)

        test_recs = generate_testing_recommendations(
            repo_root=snapshot_dir,
            indexed_files=index_result.files,
            static_result=static_res,
            api_endpoints=api_endpoints,
            security_findings=sec_res.findings,
        )
        test_rec_rows = [
            TestRecommendation(
                analysis_run_id=run.id,
                target_file=t.target_file,
                target_symbol=t.target_symbol,
                reason=t.reason,
                suggested_cases=t.suggested_cases,
                scaffold_code=t.scaffold_code,
                priority_score=t.priority_score,
                is_ai_generated=t.is_ai_generated,
            )
            for t in test_recs
        ]
        db.add_all(test_rec_rows)

        roadmap = build_modernization_roadmap(
            project_name=repo.name,
            refactorings=refactoring_recs,
            test_gaps=test_recs,
            debt_items=sec_res.debt_items,
            inferred_db_relationships_count=sum(1 for r in rel_rows if not r.is_declared),
        )
        db.add(
            DocumentationRecord(
                analysis_run_id=run.id,
                doc_type="MODERNIZATION_ROADMAP",
                content=json.dumps(asdict(roadmap), indent=2),
            )
        )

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
            "static_analysis": {
                "parsed_files": static_res.parsed_file_count,
                "skipped_unsupported_files": static_res.skipped_unsupported_count,
                "total_loc": static_res.quality_analysis.total_loc,
                "total_sloc": static_res.quality_analysis.total_sloc,
                "total_functions": static_res.quality_analysis.total_functions,
                "total_classes": static_res.quality_analysis.total_classes,
                "avg_complexity": static_res.quality_analysis.avg_complexity,
                "max_complexity": static_res.quality_analysis.max_complexity,
                "duplication_pct": static_res.quality_analysis.duplication_pct,
                "heuristic_maintainability": static_res.quality_analysis.heuristic_maintainability,
                "internal_edge_count": len(arch_edge_rows),
                "circular_dependencies": static_res.dependency_analysis.circular_dependencies,
                "max_dependency_depth": static_res.dependency_analysis.max_dependency_depth,
                "coupling_hotspots": [
                    {
                        "file_path": c.file_path,
                        "fan_in": c.fan_in,
                        "fan_out": c.fan_out,
                        "instability": c.instability,
                    }
                    for c in static_res.dependency_analysis.coupling_metrics[:20]
                ],
                "duplication_blocks": [
                    {
                        "file_a": b.file_a,
                        "line_a": b.line_a,
                        "file_b": b.file_b,
                        "line_b": b.line_b,
                        "line_count": b.line_count,
                    }
                    for b in static_res.quality_analysis.duplications[:30]
                ],
            },
            "security_scan": {
                "total_findings": len(finding_rows),
                "total_debt_items": len(debt_rows),
                "scanners": [
                    {
                        "scanner": cov.scanner,
                        "available": cov.available,
                        "status": cov.status,
                        "findings_count": cov.findings_count,
                        "detail": cov.detail,
                    }
                    for cov in sec_res.coverage
                ],
            },
            "api_db_intelligence": {
                "api_endpoints_count": len(endpoint_rows),
                "database_entities_count": len(entity_rows),
                "database_relationships_count": len(rel_rows),
                "declared_relationships_count": sum(1 for r in rel_rows if r.is_declared),
                "inferred_relationships_count": sum(1 for r in rel_rows if not r.is_declared),
            },
            "ai_indexing": {
                "chunks_indexed": len(embedding_rows),
                "embedding_dim": 1536,
                "embedding_provider": "LOCAL_FEATURE_HASH",
            },
            "recommendations": {
                "refactoring_count": len(refactoring_rows),
                "testing_gaps_count": len(test_rec_rows),
                "roadmap_waves": len(roadmap.waves),
            },
        }
        db.flush()

        # Phase 8: Executive Assessment Report Stage (REPORT)
        current_stage = AnalysisJobStage.REPORT.value
        report_job = _start_stage_job(
            db, run_id=run.id, stage=AnalysisJobStage.REPORT, celery_task_id=celery_task_id
        )
        report_job.progress_pct = 20

        report_summary = assemble_run_report_payload(db, run)
        db.add(
            AssessmentReport(
                workspace_id=run.workspace_id,
                analysis_run_id=run.id,
                generated_by=run.triggered_by,
                report_format="WEB",
                storage_ref=None,
                summary_json=report_summary,
            )
        )
        final_time = datetime.now(UTC)
        report_job.status = "COMPLETED"
        report_job.progress_pct = 100
        report_job.completed_at = final_time

        run.status = AnalysisRunStatus.COMPLETED.value
        run.completed_at = final_time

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
    except (ArchiveSecurityError, GitHubConnectorError, StorageBackendError) as exc:
        db.rollback()
        if snapshot_dir.exists() and repo.storage_ref != str(snapshot_dir.resolve()):
            shutil.rmtree(snapshot_dir, ignore_errors=True)
        err_msg = f"[{exc.code}] {exc.message}"
        _mark_stage_failed(
            db,
            run_id=run_id,
            stage=current_stage,
            run_error=err_msg,
            job_error=err_msg,
        )
        raise
    except Exception as exc:
        db.rollback()
        _mark_stage_failed(
            db,
            run_id=run_id,
            stage=current_stage,
            run_error=f"Unexpected ingestion error ({current_stage}): {exc}",
            job_error=str(exc),
        )
        raise
    finally:
        if cleanup_archive and archive_path is not None:
            archive_str = str(archive_path)
            if is_gcs_uri(archive_str):
                storage.delete_object(archive_str)
            else:
                Path(archive_str).unlink(missing_ok=True)
        if downloaded_zip is not None and downloaded_zip.exists():
            downloaded_zip.unlink(missing_ok=True)
