"""Unit tests for scanner-aware snapshot diffing and editorial PDF generation."""

from __future__ import annotations

import re
import zlib

from analysis_core.reporting.assessment_report import (
    build_assessment_report_data,
    render_assessment_pdf_bytes,
)
from analysis_core.reporting.commit_diff import compare_analysis_snapshots


def _extract_pdf_text_streams(pdf_bytes: bytes) -> str:
    """Extract readable text from compressed/uncompressed PDF content streams."""
    chunks: list[str] = []
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf_bytes, flags=re.S):
        raw = match.group(1)
        try:
            decoded = zlib.decompress(raw).decode("latin-1", errors="ignore")
        except zlib.error:
            decoded = raw.decode("latin-1", errors="ignore")
        chunks.append(decoded)
    return "\n".join(chunks)


def test_commit_diff_marks_missing_scanner_findings_as_unassessed() -> None:
    """Findings from a scanner EXECUTED in base but unavailable in target are never resolved."""
    base_run = {
        "id": "run-a",
        "coverage_summary": {
            "security_scan": {
                "scanners": [
                    {"scanner": "SEMGREP", "status": "EXECUTED"},
                    {"scanner": "CUSTOM_AST", "status": "EXECUTED"},
                ]
            },
            "static_analysis": {"total_loc": 100, "heuristic_maintainability": 80.0},
            "api_db_intelligence": {},
        },
    }
    target_run = {
        "id": "run-b",
        "coverage_summary": {
            "security_scan": {
                "scanners": [
                    {"scanner": "SEMGREP", "status": "TOOL_UNAVAILABLE"},
                    {"scanner": "CUSTOM_AST", "status": "EXECUTED"},
                ]
            },
            "static_analysis": {"total_loc": 102, "heuristic_maintainability": 80.0},
            "api_db_intelligence": {},
        },
    }
    findings_a = [
        {
            "fingerprint": "fp-semgrep-1",
            "title": "SQL injection candidate",
            "severity": "HIGH",
            "file_path": "src/db.py",
            "detection_source": "SEMGREP",
        },
        {
            "fingerprint": "fp-custom-1",
            "title": "Eval usage",
            "severity": "CRITICAL",
            "file_path": "src/util.py",
            "detection_source": "CUSTOM_AST",
        },
    ]
    findings_b = [
        {
            "fingerprint": "fp-custom-1",
            "title": "Eval usage",
            "severity": "CRITICAL",
            "file_path": "src/util.py",
            "detection_source": "CUSTOM_AST",
        }
    ]

    diff_ab = compare_analysis_snapshots(
        base_run=base_run,
        target_run=target_run,
        base_files=[{"path": "src/db.py", "sha256": "aaa"}],
        target_files=[{"path": "src/db.py", "sha256": "bbb"}],
        base_findings=findings_a,
        target_findings=findings_b,
        base_dependencies=[{"ecosystem": "pypi", "name": "fastapi"}],
        target_dependencies=[{"ecosystem": "pypi", "name": "fastapi"}],
    )
    assert diff_ab["verdict"] == "INCOMPARABLE"
    sec = diff_ab["security_delta"]
    assert sec["uncomparable_scanners"] == ["SEMGREP"]
    assert sec["unassessed_findings_count"] == 1
    assert sec["resolved_findings_count"] == 0
    assert sec["unchanged_findings_count"] == 1
    assert sec["unassessed_findings"][0]["title"] == "SQL injection candidate"

    # Reverse direction (B -> A): finding newly observed when Semgrep ran in target
    diff_ba = compare_analysis_snapshots(
        base_run=target_run,
        target_run=base_run,
        base_files=[{"path": "src/db.py", "sha256": "bbb"}],
        target_files=[{"path": "src/db.py", "sha256": "aaa"}],
        base_findings=findings_b,
        target_findings=findings_a,
        base_dependencies=[{"ecosystem": "pypi", "name": "fastapi"}],
        target_dependencies=[{"ecosystem": "pypi", "name": "fastapi"}],
    )
    assert diff_ba["security_delta"]["new_findings_count"] == 1
    assert diff_ba["security_delta"]["unassessed_findings_count"] == 0


def test_commit_diff_comparable_resolved_and_dependency_delta() -> None:
    """When both snapshots executed the same scanners, removed findings are resolved."""
    run_a = {
        "id": "run-1",
        "coverage_summary": {
            "security_scan": {"scanners": [{"scanner": "CUSTOM_AST", "status": "EXECUTED"}]},
            "static_analysis": {"total_loc": 50, "heuristic_maintainability": 75.0},
            "api_db_intelligence": {},
        },
    }
    run_b = {
        "id": "run-2",
        "coverage_summary": {
            "security_scan": {"scanners": [{"scanner": "CUSTOM_AST", "status": "EXECUTED"}]},
            "static_analysis": {"total_loc": 55, "heuristic_maintainability": 81.0},
            "api_db_intelligence": {},
        },
    }
    diff = compare_analysis_snapshots(
        base_run=run_a,
        target_run=run_b,
        base_files=[{"path": "app.py", "sha256": "111"}],
        target_files=[{"path": "app.py", "sha256": "222"}],
        base_findings=[
            {
                "fingerprint": "fp-1",
                "title": "Hardcoded token",
                "severity": "HIGH",
                "file_path": "app.py",
                "detection_source": "CUSTOM_AST",
            }
        ],
        target_findings=[],
        base_dependencies=[{"ecosystem": "npm", "name": "lodash"}],
        target_dependencies=[{"ecosystem": "npm", "name": "zod"}],
    )
    assert diff["verdict"] == "IMPROVED"
    assert diff["security_delta"]["resolved_findings_count"] == 1
    assert diff["security_delta"]["unassessed_findings_count"] == 0
    assert diff["dependencies_delta"]["added"] == ["npm:zod"]
    assert diff["dependencies_delta"]["removed"] == ["npm:lodash"]


def test_editorial_pdf_includes_header_page_numbers_and_limitation_banner() -> None:
    """PDF export must be valid, white-page editorial format with scope/limitation notice."""
    report = build_assessment_report_data(
        project_name="Demo App",
        repository_name="demo-repo",
        analysis_run_id="run-partial-1",
        source_type="ZIP",
        default_branch="main",
        coverage_summary={
            "total_files": 4,
            "analyzed_files": 3,
            "security_scan": {
                "scanners": [
                    {"scanner": "CUSTOM_AST", "status": "EXECUTED"},
                    {"scanner": "SEMGREP", "status": "TOOL_UNAVAILABLE"},
                ]
            },
        },
        languages=[],
        architecture_nodes=[],
        architecture_edges=[],
        dependencies=[],
        quality_metrics=[],
        security_findings=[],
        technical_debt=[],
        api_endpoints=[],
        database_entities=[],
        database_relationships=[],
        refactoring_recommendations=[],
        test_recommendations=[],
    ) | {
        "run_status": "PARTIAL",
        "source_type": "ZIP",
        "default_branch": "main",
        "scanner_coverage": [
            {"scanner": "CUSTOM_AST", "status": "EXECUTED"},
            {"scanner": "SEMGREP", "status": "TOOL_UNAVAILABLE"},
        ],
    }

    pdf_bytes = render_assessment_pdf_bytes(report)
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 1500
    text = _extract_pdf_text_streams(pdf_bytes)
    assert "CODEMIND AI" in text
    assert "ENGINEERING ASSESSMENT REPORT" in text
    assert "Page 1/" in text
    assert "SCOPE & LIMITATIONS" in text
    assert "SEMGREP" in text
