"""Stage 11B.10 real-world legacy repository evaluation using frozen CODEMIND B4.

Strictly static and defensive:
  - Never executes imported repository code.
  - Never installs imported dependencies.
  - Never runs offensive security scans or publishes third-party vulnerabilities.
  - Never modifies B4 code or tunes thresholds.
  - Zero external LLM calls (LOCAL_EXTRACTIVE only, ₦0 cost).
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for pkg_src in (
    ROOT / "packages" / "language-adapters" / "src",
    ROOT / "packages" / "analysis-core" / "src",
    ROOT / "packages" / "ai-core" / "src",
    ROOT,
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
    generate_refactoring_recommendations,
    generate_testing_recommendations,
)
from analysis_core.reporting.assessment_report import (  # noqa: E402
    build_assessment_report_data,
    render_assessment_markdown,
)
from analysis_core.static_analysis.pipeline import run_static_analysis  # noqa: E402

from scripts.run_research_evaluation import compute_abstention_metrics  # noqa: E402

TMP_DIR = Path(
    r"C:\Users\HP\.gemini\antigravity\brain\6208ac7a-9e6c-46c7-96db-c6a477c83087"
    r"\scratch\stage11b10_realworld_tmp"
)
OUT_DIR = ROOT / "docs" / "research" / "evidence" / "stage-11b10-2027-01-01"
B4_MANIFEST = ROOT / "docs" / "research" / "B4_CONFIGURATION_MANIFEST.json"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    # Verify B4 remains byte-exact frozen
    cfg = json.loads(B4_MANIFEST.read_text("utf-8"))
    for rel, exp in cfg["frozen_source_sha256s"].items():
        if _sha256(ROOT / rel) != exp:
            raise RuntimeError(f"FROZEN B4 HASH MISMATCH: {rel}")

    meta = json.loads((TMP_DIR / "meta.json").read_text("utf-8"))
    gt = json.loads((OUT_DIR / "real_world_ground_truth.json").read_text("utf-8"))

    repo_results: list[dict[str, Any]] = []
    all_abst: list[tuple[bool, bool]] = []
    all_prompts_out: list[dict[str, Any]] = []
    total_cites = 0
    valid_cites = 0

    for entry in gt["repositories"]:
        rk = entry["repo_key"]
        rm = meta[rk]
        repo_dir = Path(rm["extracted_dir"])
        t0 = time.perf_counter()

        idx = index_repository(repo_dir)
        st = run_static_analysis(repo_root=repo_dir, indexed_files=idx.files)
        eps = extract_api_endpoints(repo_root=repo_dir, indexed_files=idx.files)
        schema = extract_database_schema(repo_root=repo_dir, indexed_files=idx.files)
        refactorings = generate_refactoring_recommendations(
            static_result=st, security_findings=[]
        )
        test_gaps = generate_testing_recommendations(
            repo_root=repo_dir,
            indexed_files=idx.files,
            static_result=st,
            api_endpoints=eps,
            security_findings=[],
        )
        # Documentation report generation check (no third-party vulnerability claims)
        report_obj = build_assessment_report_data(
            project_name=entry["full_name"],
            repository_name=entry["full_name"],
            analysis_run_id=f"rw-{rk}-{rm['commit_sha'][:8]}",
            source_type="GITHUB_PUBLIC_PINNED",
            default_branch=rm["branch"],
            coverage_summary={
                "static_analysis": {"parsed_files": st.parsed_file_count},
                "security_scan": {
                    "note": "Omitted for third-party non-offensive static evaluation"
                },
            },
            languages=[
                {
                    "language": lg.language,
                    "file_count": lg.file_count,
                    "line_count": lg.line_count,
                }
                for lg in idx.languages
            ],
            architecture_nodes=[
                {"node_type": n.node_type, "qualified_name": n.qualified_name}
                for n in st.architecture_nodes
            ],
            architecture_edges=[
                {"source": e.source_file, "target": e.target_file}
                for e in st.architecture_edges
            ],
            dependencies=[
                {
                    "ecosystem": d.ecosystem,
                    "name": d.name,
                    "dependency_type": d.dependency_type,
                }
                for d in st.dependency_analysis.declared_dependencies
            ],
            quality_metrics=[
                {
                    "scope": q.scope,
                    "file_path": q.file_path,
                    "symbol_name": q.symbol_name,
                    "loc": q.loc,
                    "cyclomatic_complexity": q.cyclomatic_complexity,
                    "maintainability_score": q.maintainability_score,
                    "metric_kind": q.metric_kind,
                }
                for q in st.quality_analysis.records[:20]
            ],
            security_findings=[],
            technical_debt=[],
            api_endpoints=[
                {"http_method": e.http_method, "route_path": e.route_path} for e in eps
            ],
            database_entities=[{"table_name": e.table_name} for e in schema.entities],
            database_relationships=[
                {
                    "source_table": r.source_table,
                    "target_table": r.target_table,
                    "is_declared": r.is_declared,
                }
                for r in schema.relationships
            ],
            refactoring_recommendations=[
                {"title": r.title, "file_path": r.file_path} for r in refactorings
            ],
            test_recommendations=[
                {
                    "target_file": t.target_file,
                    "target_symbol": t.target_symbol,
                    "reason": t.reason,
                    "priority_score": t.priority_score,
                }
                for t in test_gaps
            ],
        )
        md_report = render_assessment_markdown(report_obj)
        analysis_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        # Sample ground-truth spot-checks
        act_ep_set = {(e.http_method.upper(), e.route_path) for e in eps}
        ep_hits = [
            f"{e['http_method']} {e['route_path']}"
            for e in entry["expected_sample_endpoints"]
            if (e["http_method"].upper(), e["route_path"]) in act_ep_set
        ]
        act_tbl_set = {e.table_name.lower() for e in schema.entities}
        tbl_hits = [
            t for t in entry["expected_db_tables_sample"] if t.lower() in act_tbl_set
        ]

        # Build bounded chunks & evaluate frozen B4 Copilot
        syms = {
            pr.file_path: [(s.qualified_name, s.start_line, s.end_line) for s in pr.symbols]
            for pr in st.parse_results
            if pr.symbols
        }
        chunks = chunk_repository_files(
            repo_root=repo_dir, indexed_files=idx.files, symbols_by_file=syms
        )
        cdicts = [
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
        bounds = {f.path: max(1, f.line_count) for f in idx.files if not f.is_binary}
        sctx = {
            "languages": [lg.language for lg in idx.languages],
            "api_endpoints": [
                {"http_method": e.http_method, "route_path": e.route_path} for e in eps
            ],
            "database_entities": [{"table_name": e.table_name} for e in schema.entities],
        }

        repo_abst: list[tuple[bool, bool]] = []
        prompt_outs: list[dict[str, Any]] = []
        for p in entry["prompts"]:
            tp0 = time.perf_counter()
            out = run_copilot_agent(
                CopilotAgentInput(
                    question=p["question"],
                    project_name=entry["full_name"],
                    chunks=cdicts,
                    file_line_bounds=bounds,
                    structural_context=sctx,
                    allow_code_egress=False,
                    require_external_llm=False,
                )
            )
            p_ms = round((time.perf_counter() - tp0) * 1000.0, 2)
            did_abst = (out.evidence_state == "INSUFFICIENT_EVIDENCE") and (
                len(out.citations) == 0
            )
            all_abst.append((bool(p["should_abstain"]), did_abst))
            repo_abst.append((bool(p["should_abstain"]), did_abst))
            for c in out.citations:
                total_cites += 1
                if c.file_path in bounds and 1 <= c.start_line <= c.end_line <= bounds[c.file_path]:
                    valid_cites += 1
            cited_files = [c.file_path for c in out.citations]
            exp_hit = (
                True
                if not p["expected_files"]
                else any(ef in cited_files for ef in p["expected_files"])
            )
            rec = {
                "repo_key": rk,
                "prompt_id": p["prompt_id"],
                "slice": p["slice"],
                "question": p["question"],
                "should_abstain": bool(p["should_abstain"]),
                "did_abstain": did_abst,
                "evidence_state": out.evidence_state,
                "query_intent": out.query_intent,
                "provider": out.provider,
                "egress_used": out.egress_used,
                "expected_file_cited": exp_hit,
                "citations": [
                    {
                        "file_path": c.file_path,
                        "start_line": c.start_line,
                        "end_line": c.end_line,
                        "symbol_name": c.symbol_name,
                    }
                    for c in out.citations
                ],
                "latency_ms": p_ms,
            }
            prompt_outs.append(rec)
            all_prompts_out.append(rec)

        rec_grounded = sum(
            1 for r in refactorings if r.file_path in bounds
        )
        repo_results.append(
            {
                "repo_key": rk,
                "full_name": entry["full_name"],
                "commit_sha": rm["commit_sha"],
                "license": entry["license"],
                "file_count": len(idx.files),
                "source_lines": rm["total_lines"],
                "languages": rm["languages"],
                "analysis_runtime_ms": analysis_ms,
                "architecture_nodes": len(st.architecture_nodes),
                "architecture_edges": len(st.architecture_edges),
                "declared_dependencies": len(st.dependency_analysis.declared_dependencies),
                "circular_dependencies": len(st.dependency_analysis.circular_dependencies),
                "api_endpoints_extracted": len(eps),
                "api_sample_hits": f"{len(ep_hits)}/{len(entry['expected_sample_endpoints'])}",
                "api_sample_hit_list": ep_hits,
                "db_entities_extracted": len(schema.entities),
                "db_sample_hits": f"{len(tbl_hits)}/{len(entry['expected_db_tables_sample'])}",
                "db_sample_hit_list": tbl_hits,
                "chunks_indexed": len(cdicts),
                "refactoring_cards": len(refactorings),
                "refactoring_grounded_paths": f"{rec_grounded}/{len(refactorings)}",
                "test_gap_cards": len(test_gaps),
                "markdown_report_bytes": len(md_report.encode("utf-8")),
                "abstention": compute_abstention_metrics(repo_abst),
                "prompts": prompt_outs,
            }
        )
        deps_n = len(st.dependency_analysis.declared_dependencies)
        ep_exp_n = len(entry["expected_sample_endpoints"])
        db_exp_n = len(entry["expected_db_tables_sample"])
        print(
            f"[RW] {rk}: {analysis_ms}ms nodes={len(st.architecture_nodes)} "
            f"edges={len(st.architecture_edges)} deps={deps_n} "
            f"eps={len(eps)} (sample {len(ep_hits)}/{ep_exp_n}) "
            f"db={len(schema.entities)} (sample {len(tbl_hits)}/{db_exp_n}) "
            f"chunks={len(cdicts)} abst={compute_abstention_metrics(repo_abst)}"
        )

    out = {
        "timestamp_utc": datetime.now(UTC).isoformat(),
        "frozen_b4_verified": True,
        "external_llm_calls": 0,
        "expenditure_ngn": 0,
        "offensive_scans_performed": False,
        "third_party_code_executed": False,
        "overall_abstention": compute_abstention_metrics(all_abst),
        "citation_structural_validity": {
            "valid": valid_cites,
            "total": total_cites,
            "rate": round(valid_cites / total_cites, 4) if total_cites else None,
        },
        "repositories": repo_results,
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "real_world_evaluation_results.json").write_text(
        json.dumps(out, indent=2) + "\n", encoding="utf-8"
    )
    print("OVERALL_RW_ABSTENTION:", out["overall_abstention"])
    print("OVERALL_RW_CITES:", out["citation_structural_validity"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
