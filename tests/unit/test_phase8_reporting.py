"""Unit tests for Phase 8 13-section assessment reports and snapshot comparison."""

from __future__ import annotations

from analysis_core.reporting import (
    build_assessment_report_data,
    compare_analysis_snapshots,
    render_assessment_markdown,
    render_assessment_pdf_bytes,
)


def test_build_and_export_13_section_assessment_report() -> None:
    report_data = build_assessment_report_data(
        project_name="FinCore",
        repository_name="fincore-api",
        analysis_run_id="11111111-1111-1111-1111-111111111111",
        source_type="ZIP",
        default_branch="main",
        coverage_summary={
            "total_files": 12,
            "analyzed_files": 10,
            "ignored_directories_pruned": 3,
            "total_bytes": 14000,
            "manifests": ["pyproject.toml"],
            "frameworks": [{"name": "FastAPI", "ecosystem": "python"}],
            "static_analysis": {
                "parsed_files": 8,
                "skipped_unsupported_files": 2,
                "total_loc": 450,
                "total_sloc": 390,
                "total_functions": 18,
                "total_classes": 4,
                "avg_complexity": 3.4,
                "max_complexity": 9,
                "duplication_pct": 1.5,
                "heuristic_maintainability": 78.5,
                "circular_dependencies": [],
                "max_dependency_depth": 3,
            },
            "security_scan": {
                "scanners": [
                    {"scanner": "CUSTOM_RULE", "status": "COMPLETED", "findings_count": 1}
                ]
            },
            "api_db_intelligence": {"api_endpoints_count": 4},
            "ai_indexing": {"chunks_indexed": 22, "embedding_dim": 1536},
        },
        languages=[
            {"language": "Python", "support_tier": "FULL", "file_count": 8, "line_count": 410}
        ],
        architecture_nodes=[{"id": "n1", "layer": "API", "node_type": "ROUTE"}],
        architecture_edges=[{"is_inferred": False, "edge_type": "IMPORTS"}],
        dependencies=[{"name": "fastapi", "ecosystem": "pypi", "is_unused_candidate": False}],
        quality_metrics=[
            {
                "scope": "FUNCTION",
                "symbol_name": "charge_card",
                "cyclomatic_complexity": 9,
                "loc": 45,
            }
        ],
        security_findings=[
            {
                "title": "Hardcoded key",
                "severity": "HIGH",
                "category": "SECRET_EXPOSURE",
                "file_path": "src/config.py",
                "start_line": 4,
                "verification_status": "OPEN",
            }
        ],
        technical_debt=[
            {
                "title": "Hardcoded key",
                "priority_score": 85,
                "risk_level": "HIGH",
                "estimated_effort_min_hrs": 1.0,
                "estimated_effort_max_hrs": 3.0,
            }
        ],
        api_endpoints=[
            {
                "http_method": "POST",
                "route_path": "/charges",
                "handler_name": "create_charge",
                "file_path": "src/routes.py",
                "line_number": 12,
                "auth_detected": True,
                "confidence": 0.95,
            }
        ],
        database_entities=[
            {"table_name": "charges", "orm_source": "SQLALCHEMY", "file_path": "src/models.py"}
        ],
        database_relationships=[{"is_declared": True}],
        refactoring_recommendations=[
            {
                "title": "Decompose charge_card",
                "category": "COMPLEXITY_DECOMPOSITION",
                "file_path": "src/service.py",
            }
        ],
        test_recommendations=[
            {
                "target_file": "src/routes.py",
                "target_symbol": "create_charge",
                "reason": "Untested route",
            }
        ],
        roadmap={
            "total_estimated_min_hrs": 3.0,
            "total_estimated_max_hrs": 7.0,
            "waves": [
                {
                    "name": "Wave 1 — Security",
                    "priority": "CRITICAL",
                    "items": [1],
                    "estimated_min_hrs": 1.0,
                    "estimated_max_hrs": 3.0,
                }
            ],
        },
        ai_chunks_count=22,
        ai_conversations_count=2,
    )

    sections = report_data["sections"]
    assert len(sections) == 13
    assert [s["number"] for s in sections] == list(range(1, 14))
    assert report_data["health_verdict"] == "ATTENTION_REQUIRED"

    md = render_assessment_markdown(report_data)
    assert "# CODEMIND AI Engineering Assessment — FinCore" in md
    assert "## 13. Sequenced Modernization Roadmap & Action Plan" in md

    pdf_bytes = render_assessment_pdf_bytes(report_data)
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 1000


def test_compare_analysis_snapshots_deltas() -> None:
    diff = compare_analysis_snapshots(
        base_run={
            "id": "base-id",
            "coverage_summary": {
                "static_analysis": {
                    "total_loc": 100,
                    "avg_complexity": 4.0,
                    "heuristic_maintainability": 70.0,
                    "duplication_pct": 5.0,
                    "circular_dependencies": [["a.py", "b.py"]],
                },
                "api_db_intelligence": {"api_endpoints_count": 2, "database_entities_count": 1},
            },
        },
        target_run={
            "id": "target-id",
            "coverage_summary": {
                "static_analysis": {
                    "total_loc": 130,
                    "avg_complexity": 2.5,
                    "heuristic_maintainability": 85.0,
                    "duplication_pct": 0.0,
                    "circular_dependencies": [],
                },
                "api_db_intelligence": {"api_endpoints_count": 3, "database_entities_count": 2},
            },
        },
        base_files=[
            {"path": "src/a.py", "sha256": "h1"},
            {"path": "src/legacy.py", "sha256": "h2"},
        ],
        target_files=[
            {"path": "src/a.py", "sha256": "h1-mod"},
            {"path": "src/new_api.py", "sha256": "h3"},
        ],
        base_findings=[
            {
                "fingerprint": "fp-old",
                "title": "Old vuln",
                "severity": "HIGH",
                "file_path": "src/a.py",
            }
        ],
        target_findings=[],
        base_dependencies=[{"ecosystem": "pypi", "name": "requests"}],
        target_dependencies=[
            {"ecosystem": "pypi", "name": "requests"},
            {"ecosystem": "pypi", "name": "httpx"},
        ],
    )

    assert diff["verdict"] == "IMPROVED"
    assert diff["files_delta"]["added"] == ["src/new_api.py"]
    assert diff["files_delta"]["removed"] == ["src/legacy.py"]
    assert diff["files_delta"]["modified"] == ["src/a.py"]
    assert diff["metrics_delta"]["loc_delta"] == 30
    assert diff["metrics_delta"]["maintainability_delta"] == 15.0
    assert diff["metrics_delta"]["circular_dependencies_delta"] == -1
    assert diff["security_delta"]["resolved_findings_count"] == 1
    assert diff["security_delta"]["new_findings_count"] == 0
    assert diff["dependencies_delta"]["added"] == ["pypi:httpx"]
