"""Unit tests for Phase 7 refactoring, testing gaps, change impact, and roadmap engines."""

from __future__ import annotations

import textwrap
from pathlib import Path

from analysis_core.ingestion.indexer import index_repository
from analysis_core.intelligence.api_extractor import extract_api_endpoints
from analysis_core.recommendations import (
    analyze_change_impact,
    build_modernization_roadmap,
    generate_refactoring_recommendations,
    generate_testing_recommendations,
)
from analysis_core.security.pipeline import run_security_and_debt_analysis
from analysis_core.static_analysis.pipeline import run_static_analysis


def test_phase7_refactoring_testing_gaps_impact_and_roadmap(tmp_path: Path) -> None:
    (tmp_path / "src" / "core").mkdir(parents=True)
    (tmp_path / "src" / "services").mkdir(parents=True)
    (tmp_path / "src" / "routers").mkdir(parents=True)
    (tmp_path / "tests").mkdir(parents=True)

    (tmp_path / "src" / "core" / "rules.py").write_text(
        textwrap.dedent(
            '''\
            def evaluate_tier(amount: float, vip: bool, coupon: str, region: str) -> float:
                if amount > 1000:
                    if vip:
                        if coupon == "GOLD":
                            if region == "EU":
                                return amount * 0.70
                            return amount * 0.75
                        return amount * 0.85
                    if region == "US":
                        return amount * 0.90
                elif amount > 500:
                    if vip or coupon == "SILVER":
                        return amount * 0.92
                elif amount < 0:
                    return 0.0
                return amount

            def covered_helper(x: int) -> int:
                return x + 1
            '''
        ),
        encoding="utf-8",
    )
    (tmp_path / "src" / "services" / "billing.py").write_text(
        "from src.core.rules import evaluate_tier\n\n"
        "def compute_charge(total: float) -> float:\n"
        "    return evaluate_tier(total, True, 'GOLD', 'EU')\n",
        encoding="utf-8",
    )
    (tmp_path / "src" / "routers" / "checkout.py").write_text(
        "from fastapi import APIRouter\n"
        "from src.services.billing import compute_charge\n\n"
        "router = APIRouter(prefix='/checkout')\n\n"
        "@router.post('/charge')\n"
        "def create_charge(total: float) -> dict:\n"
        "    return {'charge': compute_charge(total)}\n",
        encoding="utf-8",
    )
    (tmp_path / "tests" / "test_rules_helper.py").write_text(
        "from src.core.rules import covered_helper\n\n"
        "def test_covered() -> None:\n"
        "    assert covered_helper(1) == 2\n",
        encoding="utf-8",
    )

    index_res = index_repository(tmp_path)
    static_res = run_static_analysis(repo_root=tmp_path, indexed_files=index_res.files)
    sec_res = run_security_and_debt_analysis(
        repo_root=tmp_path,
        indexed_files=index_res.files,
        static_result=static_res,
    )
    endpoints = extract_api_endpoints(repo_root=tmp_path, indexed_files=index_res.files)

    refactorings = generate_refactoring_recommendations(
        static_result=static_res,
        security_findings=sec_res.findings,
    )
    assert any(
        r.category == "COMPLEXITY_DECOMPOSITION" and r.file_path == "src/core/rules.py"
        for r in refactorings
    )

    gaps = generate_testing_recommendations(
        repo_root=tmp_path,
        indexed_files=index_res.files,
        static_result=static_res,
        api_endpoints=endpoints,
        security_findings=sec_res.findings,
    )
    gap_symbols = {g.target_symbol for g in gaps}
    assert "evaluate_tier" in gap_symbols
    assert "covered_helper" not in gap_symbols
    assert any("def test_evaluate_tier" in g.scaffold_code for g in gaps)

    edges = [
        {
            "source_file": e.source_file,
            "target_file": e.target_file,
            "edge_type": e.edge_type,
            "evidence_line": e.evidence_line,
            "is_inferred": e.is_inferred,
        }
        for e in static_res.architecture_edges
    ]
    ep_dicts = [
        {
            "http_method": ep.http_method,
            "route_path": ep.route_path,
            "handler_name": ep.handler_name,
            "file_path": ep.file_path,
            "line_number": ep.line_number,
        }
        for ep in endpoints
    ]
    impact = analyze_change_impact(
        target_file="src/core/rules.py",
        target_symbol="evaluate_tier",
        edges=edges,
        all_files=[f.path for f in index_res.files],
        api_endpoints=ep_dicts,
        security_findings=[],
    )
    assert set(impact.direct_dependents) == {
        "src/services/billing.py",
        "tests/test_rules_helper.py",
    }
    assert impact.transitive_dependents == ["src/routers/checkout.py"]
    assert any(ep["route_path"] == "/checkout/charge" for ep in impact.impacted_endpoints)
    assert "tests/test_rules_helper.py" in impact.recommended_test_targets
    assert impact.impact_score > 25

    roadmap = build_modernization_roadmap(
        project_name="Sample Commerce",
        refactorings=refactorings,
        test_gaps=gaps,
        debt_items=sec_res.debt_items,
        inferred_db_relationships_count=1,
    )
    assert roadmap.is_estimate is True
    assert len(roadmap.waves) == 4
    assert roadmap.total_estimated_max_hrs >= roadmap.total_estimated_min_hrs > 0
    assert "# Modernization Roadmap — Sample Commerce" in roadmap.markdown
