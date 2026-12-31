"""Generate verified public sample payload from tests/fixtures/public_sample_repo/."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
for rel_src in (
    "packages/analysis-core/src",
    "packages/language-adapters/src",
    "packages/ai-core/src",
):
    src_path = str(ROOT / rel_src)
    if src_path not in sys.path:
        sys.path.insert(0, src_path)

from analysis_core.ingestion.indexer import index_repository  # noqa: E402
from analysis_core.intelligence.api_extractor import extract_api_endpoints  # noqa: E402
from analysis_core.recommendations import (  # noqa: E402
    analyze_change_impact,
    generate_refactoring_recommendations,
    generate_testing_recommendations,
)
from analysis_core.security.pipeline import run_security_and_debt_analysis  # noqa: E402
from analysis_core.static_analysis.pipeline import run_static_analysis  # noqa: E402

FIXTURE_DIR = ROOT / "tests" / "fixtures" / "public_sample_repo"
OUTPUT_PATH = ROOT / "apps" / "web" / "src" / "data" / "public-sample.json"


def _read_lines(rel_path: str, start: int, end: int) -> list[dict[str, Any]]:
    raw = (FIXTURE_DIR / rel_path).read_text(encoding="utf-8")
    all_lines = raw.splitlines()
    lo = max(1, start)
    hi = min(len(all_lines), end)
    return [{"line": idx, "text": all_lines[idx - 1]} for idx in range(lo, hi + 1)]


def build_public_sample_payload() -> dict[str, Any]:
    """Run deterministic CODEMIND analyzers on the redistributable TypeScript fixture."""
    index_res = index_repository(FIXTURE_DIR)
    static_res = run_static_analysis(repo_root=FIXTURE_DIR, indexed_files=index_res.files)
    endpoints = extract_api_endpoints(repo_root=FIXTURE_DIR, indexed_files=index_res.files)
    sec_res = run_security_and_debt_analysis(
        repo_root=FIXTURE_DIR,
        indexed_files=index_res.files,
        static_result=static_res,
    )
    refactor_recs = generate_refactoring_recommendations(
        static_result=static_res,
        security_findings=sec_res.findings,
    )
    test_recs = generate_testing_recommendations(
        repo_root=FIXTURE_DIR,
        indexed_files=index_res.files,
        static_result=static_res,
        api_endpoints=endpoints,
        security_findings=sec_res.findings,
    )

    edge_dicts = [
        {
            "source_file": e.source_file,
            "target_file": e.target_file,
            "edge_type": e.edge_type,
            "evidence_file": e.evidence_file,
            "evidence_line": e.evidence_line,
            "is_inferred": e.is_inferred,
        }
        for e in static_res.architecture_edges
    ]

    impact_target = "src/lib/pricing.ts"
    impact = analyze_change_impact(
        target_file=impact_target,
        target_symbol="calculateOrderTotal",
        edges=edge_dicts,
        all_files=[f.path for f in index_res.files if not f.is_ignored],
        api_endpoints=[
            {
                "http_method": ep.http_method,
                "route_path": ep.route_path,
                "handler_name": ep.handler_name,
                "file_path": ep.file_path,
                "line_number": ep.line_number,
            }
            for ep in endpoints
        ],
        security_findings=[],
    )

    nodes_out: list[dict[str, Any]] = []
    fan_in: dict[str, int] = {}
    fan_out: dict[str, int] = {}
    for e in static_res.architecture_edges:
        fan_out[e.source_file] = fan_out.get(e.source_file, 0) + 1
        fan_in[e.target_file] = fan_in.get(e.target_file, 0) + 1

    # Quality metrics per file
    file_metrics: dict[str, dict[str, Any]] = {}
    for m in static_res.quality_analysis.records:
        if m.scope == "FILE" and m.file_path:
            file_metrics[m.file_path] = {
                "loc": m.loc,
                "max_complexity": m.cyclomatic_complexity,
                "maintainability": m.maintainability_score,
            }

    for n in sorted(static_res.architecture_nodes, key=lambda x: x.qualified_name):
        qname = n.qualified_name
        nodes_out.append(
            {
                "id": qname,
                "label": Path(qname).name,
                "path": qname,
                "node_type": n.node_type,
                "layer": n.layer,
                "fan_in": fan_in.get(qname, 0),
                "fan_out": fan_out.get(qname, 0),
                "metrics": file_metrics.get(qname, {"loc": 0, "sloc": 0, "max_complexity": 1}),
            }
        )

    edges_out = [
        {
            "id": f"{e['source_file']}->{e['target_file']}:{e['evidence_line']}",
            "source": e["source_file"],
            "target": e["target_file"],
            "edge_type": e["edge_type"],
            "evidence_file": e["source_file"],
            "evidence_line": e["evidence_line"],
            "is_inferred": e["is_inferred"],
        }
        for e in sorted(edge_dicts, key=lambda x: (x["source_file"], x["target_file"]))
    ]

    pricing_metric = file_metrics.get("src/lib/pricing.ts", {})
    primary_test_rec = next(
        (t for t in test_recs if t.target_file == "src/lib/pricing.ts"),
        test_recs[0] if test_recs else None,
    )
    primary_refactor_rec = refactor_recs[0] if refactor_recs else None
    primary_debt = sec_res.debt_items[0] if sec_res.debt_items else None

    pricing_fn_complexity = max(
        (
            m.cyclomatic_complexity
            for m in static_res.quality_analysis.records
            if m.file_path == "src/lib/pricing.ts" and m.scope == "FUNCTION"
        ),
        default=pricing_metric.get("max_complexity", 1),
    )

    files_out = [
        {
            "path": f.path,
            "language": f.language or "Config",
            "line_count": f.line_count,
            "size_bytes": f.size_bytes,
            "sha256_short": f.sha256[:12],
            "is_manifest": f.is_manifest,
        }
        for f in sorted(index_res.files, key=lambda x: x.path)
        if not f.is_ignored
    ]

    steps = [
        {
            "id": "repository",
            "number": "01",
            "label": "Repository",
            "title": "Sample TypeScript service indexed locally",
            "summary": (
                f"Indexed {len(files_out)} redistributable files "
                f"({static_res.parsed_file_count} TypeScript modules parsed statically; "
                "zero code executed)."
            ),
            "selected_node": "src/lib/pricing.ts",
            "highlighted_edges": [],
            "evidence_file": "src/lib/pricing.ts",
            "evidence_start_line": 14,
            "evidence_end_line": 20,
            "excerpt": _read_lines("src/lib/pricing.ts", 14, 20),
            "classification": "MEASURED FACT",
        },
        {
            "id": "static",
            "number": "02",
            "label": "Static analysis",
            "title": "Verified AST import statement located",
            "summary": (
                "Tree-sitter resolves `calculateOrderTotal` imported on line 1 of "
                "`src/routes/checkout.ts` and line 1 of `src/routes/invoices.ts`."
            ),
            "selected_node": "src/routes/checkout.ts",
            "highlighted_edges": ["src/routes/checkout.ts->src/lib/pricing.ts:1"],
            "evidence_file": "src/routes/checkout.ts",
            "evidence_start_line": 1,
            "evidence_end_line": 5,
            "excerpt": _read_lines("src/routes/checkout.ts", 1, 5),
            "classification": "MEASURED FACT",
        },
        {
            "id": "architecture",
            "number": "03",
            "label": "Architecture",
            "title": "Two routes share one pricing module",
            "summary": (
                f"`src/lib/pricing.ts` has fan-in {fan_in.get('src/lib/pricing.ts', 0)} "
                f"and fan-out {fan_out.get('src/lib/pricing.ts', 0)}. "
                "Both checkout and invoice preview depend on it directly."
            ),
            "selected_node": "src/lib/pricing.ts",
            "highlighted_edges": [
                "src/routes/checkout.ts->src/lib/pricing.ts:1",
                "src/routes/invoices.ts->src/lib/pricing.ts:1",
            ],
            "evidence_file": "src/routes/invoices.ts",
            "evidence_start_line": 1,
            "evidence_end_line": 6,
            "excerpt": _read_lines("src/routes/invoices.ts", 1, 6),
            "classification": "MEASURED FACT",
        },
        {
            "id": "risk",
            "number": "04",
            "label": "Risk detection",
            "title": "Shared rounding logic amplifies change impact",
            "summary": (
                f"Static analysis measured cyclomatic complexity {pricing_fn_complexity} "
                f"in `calculateOrderTotal` with {len(impact.direct_dependents)} direct "
                f"dependents ({', '.join(impact.direct_dependents)}) and "
                f"{len(impact.impacted_endpoints)} endpoint(s) exposed. "
                "Potential blast radius is distinct from a confirmed security defect."
            ),
            "selected_node": "src/lib/pricing.ts",
            "highlighted_edges": [
                "src/routes/checkout.ts->src/lib/pricing.ts:1",
                "src/routes/invoices.ts->src/lib/pricing.ts:1",
            ],
            "evidence_file": "src/lib/pricing.ts",
            "evidence_start_line": 34,
            "evidence_end_line": 42,
            "excerpt": _read_lines("src/lib/pricing.ts", 34, 42),
            "classification": "HEURISTIC IMPACT",
        },
        {
            "id": "recommendations",
            "number": "05",
            "label": "Recommendations",
            "title": "Add boundary tests before modifying pricing math",
            "summary": (
                primary_test_rec.reason
                if primary_test_rec
                else (
                    primary_refactor_rec.problem_statement
                    if primary_refactor_rec
                    else (
                        "Verify discount clamping (0%–50%), taxable filtering, and "
                        "`applyRounding` true/false across both route callers."
                    )
                )
            ),
            "selected_node": "src/lib/pricing.ts",
            "highlighted_edges": [
                "src/routes/checkout.ts->src/lib/pricing.ts:1",
                "src/routes/invoices.ts->src/lib/pricing.ts:1",
            ],
            "evidence_file": "src/lib/pricing.ts",
            "evidence_start_line": 14,
            "evidence_end_line": 22,
            "excerpt": _read_lines("src/lib/pricing.ts", 14, 22),
            "classification": "EVIDENCE-BACKED SUGGESTION",
            "action_detail": (
                primary_refactor_rec.proposed_change
                if primary_refactor_rec
                else (
                    "Cover negative/over-50% discount clamping and rounding toggles "
                    "with deterministic unit tests before refactoring checkout or invoice routes."
                )
            ),
            "debt_note": (
                f"{primary_debt.title} (est. "
                f"{primary_debt.estimated_effort_min_hrs}-{primary_debt.estimated_effort_max_hrs}h)"
                if primary_debt
                else "No custom-rule security defects triggered on this clean sample."
            ),
        },
    ]

    return {
        "fixture_name": "billing-sample-service",
        "fixture_source": "tests/fixtures/public_sample_repo",
        "generator": "scripts/generate_public_sample.py",
        "label": "Sample repository",
        "is_isolated_static_fixture": True,
        "summary": {
            "files_indexed": len(files_out),
            "modules_parsed": static_res.parsed_file_count,
            "internal_edges": len(edges_out),
            "api_endpoints": len(endpoints),
            "security_findings_custom_rules": len(sec_res.findings),
            "pricing_fan_in": fan_in.get("src/lib/pricing.ts", 0),
            "pricing_function_complexity": pricing_fn_complexity,
            "impact_direct_dependents": impact.direct_dependents,
            "impact_endpoints_count": len(impact.impacted_endpoints),
            "test_recommendations_count": len(test_recs),
        },
        "files": files_out,
        "nodes": nodes_out,
        "edges": edges_out,
        "endpoints": [
            {
                "http_method": ep.http_method,
                "route_path": ep.route_path,
                "handler_name": ep.handler_name,
                "file_path": ep.file_path,
                "line_number": ep.line_number,
            }
            for ep in endpoints
        ],
        "steps": steps,
    }


def main() -> None:
    payload = build_public_sample_payload()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {OUTPUT_PATH} ({OUTPUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
