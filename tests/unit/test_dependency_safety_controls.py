"""Defensive regression tests verifying compensating controls for KI-013.

Confirms that CODEMIND AI does not directly import orjson, PIL, or ImageMath,
uses standard FastAPI JSONResponse (not ORJSONResponse), and generates PDF
reports solely from internal structured text/table data.
"""

from __future__ import annotations

import ast
from pathlib import Path

from codemind_api.main import create_app
from fastapi.responses import JSONResponse

ROOT = Path(__file__).resolve().parents[2]
SCAN_ROOTS = [ROOT / "apps", ROOT / "packages"]
DISALLOWED_DIRECT_IMPORTS = {"orjson", "PIL", "ImageMath"}


def test_no_direct_orjson_or_pil_imports_in_first_party_code() -> None:
    """First-party backend/worker/analysis code must not directly import orjson or PIL."""
    violations: list[str] = []
    for base in SCAN_ROOTS:
        for py_file in base.rglob("*.py"):
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".", 1)[0]
                        if top in DISALLOWED_DIRECT_IMPORTS:
                            rel = py_file.relative_to(ROOT)
                            violations.append(f"{rel}:{node.lineno} import {alias.name}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    top = node.module.split(".", 1)[0]
                    if top in DISALLOWED_DIRECT_IMPORTS:
                        rel = py_file.relative_to(ROOT)
                        violations.append(f"{rel}:{node.lineno} from {node.module}")
    assert violations == [], f"Unexpected direct imports: {violations}"


def test_fastapi_default_response_class_is_stdlib_json() -> None:
    """FastAPI must not default to ORJSONResponse."""
    app = create_app()
    assert app.router.default_response_class is not None
    default_cls = app.router.default_response_class
    assert getattr(default_cls, "value", default_cls) is JSONResponse


def test_pdf_generator_emits_valid_pdf_without_loading_imagemath() -> None:
    """Assessment PDF export produces valid %PDF- bytes from internal text/tables."""
    import sys

    from analysis_core.reporting.assessment_report import (
        build_assessment_report_data,
        render_assessment_pdf_bytes,
    )

    assert "PIL.ImageMath" not in sys.modules
    report = build_assessment_report_data(
        project_name="Defensive PDF Check",
        repository_name="internal-fixture",
        analysis_run_id="00000000-0000-0000-0000-000000000001",
        source_type="ZIP",
        default_branch="main",
        coverage_summary={"total_files": 1, "analyzed_files": 1, "security_scan": {}},
        languages=[{"language": "python", "file_count": 1, "line_count": 10}],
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
    )
    pdf_bytes = render_assessment_pdf_bytes(report)
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 500
    assert "PIL.ImageMath" not in sys.modules
