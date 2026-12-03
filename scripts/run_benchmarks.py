"""Reproducible Phase 9 empirical benchmark runner for RQ1, RQ2, RQ3, and performance."""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
import time
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parents[1]
for pkg_src in (
    ROOT / "packages" / "language-adapters" / "src",
    ROOT / "packages" / "analysis-core" / "src",
    ROOT / "packages" / "ai-core" / "src",
):
    if str(pkg_src) not in sys.path:
        sys.path.insert(0, str(pkg_src))

from ai_core import (  # noqa: E402
    CopilotAgentInput,
    chunk_repository_files,
    embed_text_deterministic,
    run_copilot_agent,
)
from analysis_core.ingestion.indexer import index_repository  # noqa: E402
from analysis_core.intelligence.api_extractor import extract_api_endpoints  # noqa: E402
from analysis_core.intelligence.db_extractor import extract_database_schema  # noqa: E402
from analysis_core.recommendations import (  # noqa: E402
    build_modernization_roadmap,
    generate_refactoring_recommendations,
    generate_testing_recommendations,
)
from analysis_core.reporting import (  # noqa: E402
    build_assessment_report_data,
    render_assessment_pdf_bytes,
)
from analysis_core.security.pipeline import run_security_and_debt_analysis  # noqa: E402
from analysis_core.static_analysis.pipeline import run_static_analysis  # noqa: E402


def compute_prf1(expected: set[tuple[Any, ...]], actual: set[tuple[Any, ...]]) -> dict[str, Any]:
    """Compute exact True Positives, False Positives, False Negatives, Precision, Recall, F1."""
    tp = len(expected & actual)
    fp = len(actual - expected)
    fn = len(expected - actual)
    precision = 1.0 if (tp + fp) == 0 and fn == 0 else (tp / (tp + fp) if (tp + fp) > 0 else 0.0)
    recall = 1.0 if (tp + fn) == 0 and fp == 0 else (tp / (tp + fn) if (tp + fn) > 0 else 0.0)
    f1 = (
        1.0
        if (tp + fp + fn) == 0
        else ((2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0)
    )
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def _git_head_sha() -> str:
    try:
        proc = subprocess.run(  # noqa: S603
            ["git", "rev-parse", "--short", "HEAD"],  # noqa: S607
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        return proc.stdout.strip() or "unknown"
    except OSError:
        return "unknown"


def evaluate_single_benchmark(manifest_path: Path) -> dict[str, Any]:
    """Execute full deterministic + AI RAG pipeline against a single ground-truth manifest."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    repo_dir = ROOT / manifest["repo_dir"]

    t0 = time.perf_counter()
    idx_res = index_repository(repo_dir)
    t_index_ms = round((time.perf_counter() - t0) * 1000, 2)

    t1 = time.perf_counter()
    static_res = run_static_analysis(repo_root=repo_dir, indexed_files=idx_res.files)
    t_static_ms = round((time.perf_counter() - t1) * 1000, 2)

    t2 = time.perf_counter()
    sec_res = run_security_and_debt_analysis(
        repo_root=repo_dir,
        indexed_files=idx_res.files,
        static_result=static_res,
    )
    t_sec_ms = round((time.perf_counter() - t2) * 1000, 2)

    t3 = time.perf_counter()
    endpoints = extract_api_endpoints(repo_root=repo_dir, indexed_files=idx_res.files)
    schema_res = extract_database_schema(repo_root=repo_dir, indexed_files=idx_res.files)
    t_intel_ms = round((time.perf_counter() - t3) * 1000, 2)

    t4 = time.perf_counter()
    symbols_by_file = {
        pr.file_path: [(s.qualified_name, s.start_line, s.end_line) for s in pr.symbols]
        for pr in static_res.parse_results
        if pr.symbols
    }
    chunks = chunk_repository_files(
        repo_root=repo_dir,
        indexed_files=idx_res.files,
        symbols_by_file=symbols_by_file,
    )
    chunk_dicts = [
        {
            "file_path": c.file_path,
            "start_line": c.start_line,
            "end_line": c.end_line,
            "symbol_name": c.symbol_name,
            "snippet": c.chunk_text,
            "embedding": embed_text_deterministic(c.chunk_text),
        }
        for c in chunks
    ]
    t_embed_ms = round((time.perf_counter() - t4) * 1000, 2)

    t5 = time.perf_counter()
    refactorings = generate_refactoring_recommendations(
        static_result=static_res,
        security_findings=sec_res.findings,
    )
    test_gaps = generate_testing_recommendations(
        repo_root=repo_dir,
        indexed_files=idx_res.files,
        static_result=static_res,
        api_endpoints=endpoints,
        security_findings=sec_res.findings,
    )
    roadmap = build_modernization_roadmap(
        project_name=manifest["name"],
        refactorings=refactorings,
        test_gaps=test_gaps,
        debt_items=sec_res.debt_items,
        inferred_db_relationships_count=sum(
            1 for r in schema_res.relationships if not r.is_declared
        ),
    )
    report_data = build_assessment_report_data(
        project_name=manifest["name"],
        repository_name=manifest["name"],
        analysis_run_id="benchmark-run",
        source_type="ZIP",
        default_branch="main",
        coverage_summary={
            "total_files": idx_res.total_files,
            "analyzed_files": idx_res.analyzed_files,
            "total_bytes": idx_res.total_bytes,
            "static_analysis": {
                "parsed_files": static_res.parsed_file_count,
                "total_loc": static_res.quality_analysis.total_loc,
                "total_sloc": static_res.quality_analysis.total_sloc,
                "avg_complexity": static_res.quality_analysis.avg_complexity,
                "max_complexity": static_res.quality_analysis.max_complexity,
                "duplication_pct": static_res.quality_analysis.duplication_pct,
                "heuristic_maintainability": static_res.quality_analysis.heuristic_maintainability,
                "circular_dependencies": static_res.dependency_analysis.circular_dependencies,
            },
        },
        languages=[
            {
                "language": lang.language,
                "support_tier": lang.support_tier.value,
                "file_count": lang.file_count,
            }
            for lang in idx_res.languages
        ],
        architecture_nodes=[
            {"id": n.qualified_name, "layer": n.layer} for n in static_res.architecture_nodes
        ],
        architecture_edges=[{"is_inferred": e.is_inferred} for e in static_res.architecture_edges],
        dependencies=[
            {
                "name": d.name,
                "ecosystem": d.ecosystem,
                "is_unused_candidate": d.is_unused_candidate,
            }
            for d in static_res.dependency_analysis.declared_dependencies
        ],
        quality_metrics=[
            {
                "scope": m.scope,
                "symbol_name": m.symbol_name,
                "cyclomatic_complexity": m.cyclomatic_complexity,
                "loc": m.loc,
            }
            for m in static_res.quality_analysis.records
        ],
        security_findings=[
            {
                "title": f.title,
                "severity": f.severity.value,
                "category": f.category,
                "file_path": f.file_path,
                "start_line": f.start_line,
                "verification_status": "OPEN",
            }
            for f in sec_res.findings
        ],
        technical_debt=[asdict(d) for d in sec_res.debt_items],
        api_endpoints=[asdict(ep) for ep in endpoints],
        database_entities=[asdict(ent) for ent in schema_res.entities],
        database_relationships=[asdict(rel) for rel in schema_res.relationships],
        refactoring_recommendations=[asdict(r) for r in refactorings],
        test_recommendations=[asdict(g) for g in test_gaps],
        roadmap=asdict(roadmap),
        ai_chunks_count=len(chunk_dicts),
    )
    pdf_bytes = render_assessment_pdf_bytes(report_data)
    t_report_ms = round((time.perf_counter() - t5) * 1000, 2)

    # RQ1a: Internal edges
    exp_edges = {
        (e["source_file"], e["target_file"]) for e in manifest["expected_architecture_edges"]
    }
    act_edges = {(e.source_file, e.target_file) for e in static_res.architecture_edges}
    rq1_edges = compute_prf1(exp_edges, act_edges)

    # RQ1b: API endpoints
    exp_eps = {(e["http_method"], e["route_path"]) for e in manifest["expected_api_endpoints"]}
    act_eps = {(e.http_method, e.route_path) for e in endpoints}
    rq1_endpoints = compute_prf1(exp_eps, act_eps)

    # RQ1c: DB relationships
    exp_rels = {
        (r["source_table"], r["target_table"], bool(r["is_declared"]))
        for r in manifest["expected_db_relationships"]
    }
    act_rels = {(r.source_table, r.target_table, r.is_declared) for r in schema_res.relationships}
    rq1_db_rels = compute_prf1(exp_rels, act_rels)

    # RQ2: Security detections (CUSTOM_RULE deterministic fixtures)
    exp_sec = {(s["file_path"], s["rule_id"]) for s in manifest["expected_security_findings"]}
    act_sec = {(f.file_path, f.rule_id) for f in sec_res.findings}
    rq2_security = compute_prf1(exp_sec, act_sec)

    # RQ3: AI Copilot Grounding, Privacy Egress Control & Citation Verification
    file_bounds = {f.path: max(1, f.line_count) for f in idx_res.files if not f.is_binary}
    total_cites = 0
    valid_cites = 0
    queries = list(manifest.get("copilot_queries") or [])
    for q in queries:
        out = run_copilot_agent(
            CopilotAgentInput(
                question=q,
                project_name=manifest["name"],
                chunks=chunk_dicts,
                file_line_bounds=file_bounds,
                allow_code_egress=False,
            )
        )
        assert out.egress_used is False
        for c in out.citations:
            total_cites += 1
            if (
                c.file_path in file_bounds
                and 1 <= c.start_line <= c.end_line <= file_bounds[c.file_path]
            ):
                valid_cites += 1

    # Adversarial hallucination rejection test against first real file
    first_real = next(iter(file_bounds), "")
    hallucination_rejected = True
    if first_real:
        def _hallucinating_mock(request: httpx.Request) -> httpx.Response:
            payload = {
                "answer": "Grounded plus fabricated path test.",
                "citations": [
                    {"file_path": "nonexistent/hallucinated.py", "start_line": 1, "end_line": 20},
                    {"file_path": first_real, "start_line": 1, "end_line": 99999},
                ],
            }
            return httpx.Response(
                200,
                json={
                    "choices": [{"message": {"content": json.dumps(payload)}}],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 5},
                },
            )

        adv_out = run_copilot_agent(
            CopilotAgentInput(
                question=queries[0] if queries else "Summarize repo",
                project_name=manifest["name"],
                chunks=chunk_dicts,
                file_line_bounds=file_bounds,
                allow_code_egress=True,
                provider_name="OPENAI",
                api_key="bench-mock-key",
                http_client=httpx.Client(transport=httpx.MockTransport(_hallucinating_mock)),
            )
        )
        hallucination_rejected = all(
            c.file_path in file_bounds and c.end_line <= file_bounds[c.file_path]
            for c in adv_out.citations
        ) and not any(c.file_path == "nonexistent/hallucinated.py" for c in adv_out.citations)

    return {
        "benchmark": manifest["name"],
        "files_indexed": idx_res.total_files,
        "rq1_architecture_edges": rq1_edges,
        "rq1_api_endpoints": rq1_endpoints,
        "rq1_db_relationships": rq1_db_rels,
        "rq2_security_findings": rq2_security,
        "rq3_ai_grounding": {
            "queries_tested": len(queries),
            "total_citations": total_cites,
            "valid_citations": valid_cites,
            "citation_validity_rate": round(valid_cites / total_cites, 4) if total_cites else 1.0,
            "hallucinated_citation_rejected": hallucination_rejected,
        },
        "artifacts_generated": {
            "report_sections": len(report_data["sections"]),
            "pdf_bytes": len(pdf_bytes),
            "refactoring_recommendations": len(refactorings),
            "testing_gaps": len(test_gaps),
        },
        "timings_ms": {
            "index": t_index_ms,
            "static_analysis": t_static_ms,
            "security_and_debt": t_sec_ms,
            "api_and_db": t_intel_ms,
            "chunk_and_embed": t_embed_ms,
            "recommendations_and_pdf_report": t_report_ms,
            "total_ms": round(
                t_index_ms + t_static_ms + t_sec_ms + t_intel_ms + t_embed_ms + t_report_ms, 2
            ),
        },
    }


def _aggregate_micro(results: list[dict[str, Any]], metric_key: str) -> dict[str, Any]:
    tp = sum(int(r[metric_key]["tp"]) for r in results)
    fp = sum(int(r[metric_key]["fp"]) for r in results)
    fn = sum(int(r[metric_key]["fn"]) for r in results)
    precision = 1.0 if (tp + fp) == 0 and fn == 0 else (tp / (tp + fp) if (tp + fp) > 0 else 0.0)
    recall = 1.0 if (tp + fn) == 0 and fp == 0 else (tp / (tp + fn) if (tp + fn) > 0 else 0.0)
    f1 = (
        1.0
        if (tp + fp + fn) == 0
        else ((2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0)
    )
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def run_all_benchmarks() -> dict[str, Any]:
    """Run all manifest benchmarks and return aggregated empirical evaluation evidence."""
    manifest_dir = ROOT / "tests" / "benchmarks" / "manifests"
    manifests = sorted(manifest_dir.glob("*.json"))
    results = [evaluate_single_benchmark(p) for p in manifests]

    summary = {
        "generated_at": datetime.now(UTC).isoformat(),
        "git_commit": _git_head_sha(),
        "environment": {
            "os": platform.platform(),
            "python_version": sys.version.split()[0],
            "external_binaries": {
                "semgrep": "not_installed_on_windows_host",
                "osv_scanner": "not_installed_on_windows_host",
            },
        },
        "benchmarks": results,
        "aggregate_micro": {
            "rq1_architecture_edges": _aggregate_micro(results, "rq1_architecture_edges"),
            "rq1_api_endpoints": _aggregate_micro(results, "rq1_api_endpoints"),
            "rq1_db_relationships": _aggregate_micro(results, "rq1_db_relationships"),
            "rq2_security_findings_custom_rules": _aggregate_micro(
                results, "rq2_security_findings"
            ),
        },
    }
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Execute CODEMIND AI Phase 9 benchmarks.")
    parser.add_argument(
        "--write-evidence",
        action="store_true",
        help="Write JSON results to docs/research/evidence/benchmark_results_phase9.json",
    )
    args = parser.parse_args()

    payload = run_all_benchmarks()
    if args.write_evidence:
        out_path = ROOT / "docs" / "research" / "evidence" / "benchmark_results_phase9.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print(json.dumps(payload["aggregate_micro"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
