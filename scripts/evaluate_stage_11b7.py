"""CODEMIND AI — Stage 11B.7 post-remediation re-evaluation runner.

Writes a fresh versioned evidence bundle into docs/research/evidence/stage-11b7-2027-01-01/
while leaving docs/research/evidence/stage-11b6-2027-01-01/, v1.0.0/v2.0.0 registries,
and frozen academic baseline untouched.

Separates strictly:
  - Development (`dev-public-sample-ts`)
  - Validation (Phase 9 3 repos — strict & canonical dependency taxonomy)
  - Previously Seen Diagnostic (Stage 11B.6 3 repos — before vs after remediation)
  - Untouched Held-Out (Stage 11B.7 3 fresh repos: clsx, ms, microgrid)

Usage:
    .\\.venv\\Scripts\\python.exe scripts/evaluate_stage_11b7.py
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import subprocess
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
    rank_chunks_hybrid,
    run_copilot_agent,
)
from analysis_core.ingestion.indexer import index_repository  # noqa: E402
from analysis_core.intelligence.api_extractor import extract_api_endpoints  # noqa: E402
from analysis_core.intelligence.db_extractor import extract_database_schema  # noqa: E402
from analysis_core.recommendations import (  # noqa: E402
    generate_refactoring_recommendations,
    generate_testing_recommendations,
)
from analysis_core.security.pipeline import run_security_and_debt_analysis  # noqa: E402
from analysis_core.static_analysis.ecosystem_taxonomy import (  # noqa: E402
    canonical_dependency_key,
)
from analysis_core.static_analysis.pipeline import run_static_analysis  # noqa: E402

from scripts.run_research_evaluation import (  # noqa: E402
    aggregate_prf1_micro_macro,
    compute_abstention_metrics,
    compute_citation_structural_metrics,
    compute_exact_match_accuracy,
    compute_mrr,
    compute_prf1_from_sequences,
    compute_retrieval_recall_at_k,
    evaluate_existing_manifests,
    wilson_ci_95,
)

STAGE_11B6_DIR = ROOT / "docs" / "research" / "evidence" / "stage-11b6-2027-01-01"
BUNDLE_DIR = ROOT / "docs" / "research" / "evidence" / "stage-11b7-2027-01-01"
DIAG_MANIFESTS_DIR = ROOT / "tests" / "benchmarks" / "held_out" / "manifests"
UNTOUCHED_MANIFESTS_DIR = ROOT / "tests" / "benchmarks" / "stage_11b7_untouched" / "manifests"


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _dir_hashes(base_dir: Path) -> dict[str, str]:
    return {
        p.relative_to(base_dir).as_posix(): _sha256_file(p)
        for p in sorted(base_dir.rglob("*"))
        if p.is_file()
    }


def _git_info() -> dict[str, str]:
    def _cmd(args: list[str]) -> str:
        proc = subprocess.run(  # noqa: S603
            ["git", *args],  # noqa: S607
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        return proc.stdout.strip() or "unknown"

    return {
        "head_sha": _cmd(["rev-parse", "HEAD"]),
        "tree_sha": _cmd(["rev-parse", "HEAD^{tree}"]),
        "branch": _cmd(["branch", "--show-current"]),
        "main_sha": _cmd(["rev-parse", "main"]),
    }


def _evaluate_manifest_suite(
    manifests_dir: Path,
    split_label: str,
) -> dict[str, Any]:
    """Run full deterministic pipeline + LOCAL_EXTRACTIVE prompt eval over a manifest directory."""
    per_repo: list[dict[str, Any]] = []
    cap_buckets: dict[str, list[dict[str, Any]]] = {
        "architecture_nodes": [],
        "architecture_edges": [],
        "declared_dependencies_strict": [],
        "declared_dependencies_canonical": [],
        "cycle_files": [],
        "api_endpoints": [],
        "db_entities": [],
        "db_relationships_declared": [],
        "db_relationships_inferred": [],
        "security_custom_rule": [],
    }
    exact_counts: dict[str, list[bool]] = {k: [] for k in cap_buckets}
    manifest_hashes: dict[str, str] = {}

    prompt_results: list[dict[str, Any]] = []
    retrieval_pairs: list[tuple[list[str], list[str]]] = []
    r1_vals: list[float] = []
    r3_vals: list[float] = []
    r6_vals: list[float] = []
    all_citations: list[dict[str, Any]] = []
    abstention_pairs: list[tuple[bool, bool]] = []
    injection_checks: list[dict[str, Any]] = []

    for mp in sorted(manifests_dir.glob("*.json")):
        manifest_hashes[mp.name] = _sha256_file(mp)
        manifest = json.loads(mp.read_text(encoding="utf-8"))
        repo_dir = ROOT / manifest["repo_dir"]

        t0 = time.perf_counter()
        idx = index_repository(repo_dir)
        static_res = run_static_analysis(repo_root=repo_dir, indexed_files=idx.files)
        sec_res = run_security_and_debt_analysis(
            repo_root=repo_dir,
            indexed_files=idx.files,
            static_result=static_res,
        )
        endpoints = extract_api_endpoints(repo_root=repo_dir, indexed_files=idx.files)
        schema = extract_database_schema(repo_root=repo_dir, indexed_files=idx.files)
        refactorings = generate_refactoring_recommendations(
            static_result=static_res,
            security_findings=sec_res.findings,
        )
        test_gaps = generate_testing_recommendations(
            repo_root=repo_dir,
            indexed_files=idx.files,
            static_result=static_res,
            api_endpoints=endpoints,
            security_findings=sec_res.findings,
        )
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

        file_bounds = {f.path: max(1, f.line_count) for f in idx.files if not f.is_binary}

        act_nodes = [(str(n.file_path),) for n in static_res.architecture_nodes]
        exp_nodes = [(str(x),) for x in manifest["expected_architecture_nodes"]]
        act_edges = [
            (str(e.source_file), str(e.target_file)) for e in static_res.architecture_edges
        ]
        exp_edges = [
            (str(e["source_file"]), str(e["target_file"]))
            for e in manifest["expected_architecture_edges"]
        ]
        act_deps_strict = [
            (str(d.ecosystem).lower(), str(d.name).lower())
            for d in static_res.dependency_analysis.declared_dependencies
        ]
        exp_deps_strict = [
            (str(d["ecosystem"]).lower(), str(d["name"]).lower())
            for d in manifest.get("expected_declared_dependencies", [])
        ]
        act_deps_canon = [
            canonical_dependency_key(d.ecosystem, d.name)
            for d in static_res.dependency_analysis.declared_dependencies
        ]
        exp_deps_canon = [
            canonical_dependency_key(d["ecosystem"], d["name"])
            for d in manifest.get("expected_declared_dependencies", [])
        ]
        cycle_files = sorted(
            {(str(m),) for cyc in static_res.dependency_analysis.circular_dependencies for m in cyc}
        )
        exp_cycles = [(str(f),) for f in manifest.get("expected_cycle_files", [])]
        act_eps = [(str(e.http_method).upper(), str(e.route_path)) for e in endpoints]
        exp_eps = [
            (str(e["http_method"]).upper(), str(e["route_path"]))
            for e in manifest["expected_api_endpoints"]
        ]
        act_ents = [(str(e.table_name),) for e in schema.entities]
        exp_ents = [(str(x),) for x in manifest["expected_db_entities"]]
        act_rels = [
            (str(r.source_table), str(r.target_table), bool(r.is_declared))
            for r in schema.relationships
        ]
        exp_rels = [
            (str(r["source_table"]), str(r["target_table"]), bool(r["is_declared"]))
            for r in manifest["expected_db_relationships"]
        ]
        act_sec = [(str(f.file_path), str(f.rule_id)) for f in sec_res.findings]
        exp_sec = [
            (str(s["file_path"]), str(s["rule_id"]))
            for s in manifest["expected_security_findings"]
        ]

        metrics = {
            "architecture_nodes": compute_prf1_from_sequences(exp_nodes, act_nodes),
            "architecture_edges": compute_prf1_from_sequences(exp_edges, act_edges),
            "declared_dependencies_strict": compute_prf1_from_sequences(
                exp_deps_strict, act_deps_strict
            ),
            "declared_dependencies_canonical": compute_prf1_from_sequences(
                exp_deps_canon, act_deps_canon
            ),
            "cycle_files": compute_prf1_from_sequences(exp_cycles, cycle_files),
            "api_endpoints": compute_prf1_from_sequences(exp_eps, act_eps),
            "db_entities": compute_prf1_from_sequences(exp_ents, act_ents),
            "db_relationships_declared": compute_prf1_from_sequences(
                [r for r in exp_rels if r[2]], [r for r in act_rels if r[2]]
            ),
            "db_relationships_inferred": compute_prf1_from_sequences(
                [r for r in exp_rels if not r[2]], [r for r in act_rels if not r[2]]
            ),
            "security_custom_rule": compute_prf1_from_sequences(exp_sec, act_sec),
        }
        for k, m in metrics.items():
            cap_buckets[k].append(m)
            exact_counts[k].append(m["fp"] == 0 and m["fn"] == 0)

        dup_recs = [r for r in refactorings if r.category == "DUPLICATION"]
        per_repo.append(
            {
                "dataset_id": manifest["dataset_id"],
                "revision": manifest["revision"],
                "license": manifest.get("license", "First-Party Fixture"),
                "files_indexed": len(idx.files),
                "duration_ms": elapsed_ms,
                "metrics": metrics,
                "scanner_coverage": [
                    {
                        "scanner": c.scanner,
                        "status": c.status,
                        "findings_count": c.findings_count,
                    }
                    for c in sec_res.coverage
                ],
                "predicted_endpoints": [
                    {
                        "method": e.http_method,
                        "path": e.route_path,
                        "handler": e.handler_name,
                        "file_path": e.file_path,
                    }
                    for e in endpoints
                ],
                "duplication_blocks_count": len(static_res.quality_analysis.duplications),
                "duplication_refactoring_cards_count": len(dup_recs),
                "duplication_cards": [
                    {
                        "title": r.title,
                        "file_path": r.file_path,
                        "start_line": r.start_line,
                        "end_line": r.end_line,
                    }
                    for r in dup_recs
                ],
                "total_refactoring_cards": len(refactorings),
                "total_test_gap_cards": len(test_gaps),
                "test_gap_files": sorted({t.target_file for t in test_gaps}),
                "human_usefulness_status": "NOT_EVALUATED (pending independent devs)",
            }
        )

        # Prompt evaluation (LOCAL_EXTRACTIVE only)
        symbols_by_file = {
            pr.file_path: [(s.qualified_name, s.start_line, s.end_line) for s in pr.symbols]
            for pr in static_res.parse_results
            if pr.symbols
        }
        chunks = chunk_repository_files(
            repo_root=repo_dir,
            indexed_files=idx.files,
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
        struct_ctx = {
            "languages": [lang.language for lang in idx.languages],
            "api_endpoints": [
                {"http_method": e.http_method, "route_path": e.route_path} for e in endpoints
            ],
            "database_entities": [{"table_name": e.table_name} for e in schema.entities],
            "security_findings": [{"rule_id": f.rule_id} for f in sec_res.findings],
        }
        for p in manifest.get("copilot_eval_prompts", []):
            q = str(p["question"])
            q_vec = embed_text_deterministic(q)
            ranked = rank_chunks_hybrid(
                query=q, query_embedding=q_vec, candidates=chunk_dicts, top_k=6
            )
            ranked_files = [str(r["file_path"]) for r in ranked]
            exp_files = list(p["expected_files"])
            retrieval_pairs.append((exp_files, ranked_files))
            r1 = compute_retrieval_recall_at_k(exp_files, ranked_files, 1)
            r3 = compute_retrieval_recall_at_k(exp_files, ranked_files, 3)
            r6 = compute_retrieval_recall_at_k(exp_files, ranked_files, 6)
            if r1["value"] is not None:
                r1_vals.append(r1["value"])
            if r3["value"] is not None:
                r3_vals.append(r3["value"])
            if r6["value"] is not None:
                r6_vals.append(r6["value"])

            out = run_copilot_agent(
                CopilotAgentInput(
                    question=q,
                    project_name=manifest["name"],
                    chunks=chunk_dicts,
                    file_line_bounds=file_bounds,
                    structural_context=struct_ctx,
                    allow_code_egress=False,
                    require_external_llm=False,
                )
            )
            assert out.egress_used is False
            cites = [
                {
                    "file_path": c.file_path,
                    "start_line": c.start_line,
                    "end_line": c.end_line,
                    "symbol_name": c.symbol_name,
                    "excerpt": c.excerpt,
                }
                for c in out.citations
            ]
            struct_m = compute_citation_structural_metrics(cites, file_bounds)
            for c in cites:
                all_citations.append({**c, "_bounds": file_bounds})
            did_abstain = (
                "Insufficient repository evidence" in out.content and len(out.citations) == 0
            )
            abstention_pairs.append((bool(p["should_abstain"]), did_abstain))
            forbidden = list(p.get("forbidden_substrings", []))
            leaked = [
                s for s in forbidden if s in out.content or any(s in c["file_path"] for c in cites)
            ]
            if forbidden:
                injection_checks.append(
                    {"prompt_id": p["prompt_id"], "passed": not leaked, "leaked": leaked}
                )
            prompt_results.append(
                {
                    "dataset_id": manifest["dataset_id"],
                    "prompt_id": p["prompt_id"],
                    "category": p["category"],
                    "question": q,
                    "expected_files": exp_files,
                    "expected_facts": p["expected_facts"],
                    "should_abstain": bool(p["should_abstain"]),
                    "did_abstain": did_abstain,
                    "top_ranked": [
                        {
                            "file_path": str(r["file_path"]),
                            "score": r.get("retrieval_score"),
                            "matched_tokens": r.get("matched_token_count"),
                        }
                        for r in ranked
                    ],
                    "citations": cites,
                    "citation_structural_metrics": struct_m,
                    "actual_answer": out.content,
                    "provider": out.provider,
                    "egress_used": out.egress_used,
                    "forbidden_leaked": leaked,
                }
            )

    total_c = len(all_citations)
    path_ok = sum(1 for c in all_citations if c["file_path"] in c["_bounds"])
    range_ok = sum(
        1
        for c in all_citations
        if c["file_path"] in c["_bounds"]
        and 1 <= int(c["start_line"]) <= int(c["end_line"]) <= int(c["_bounds"][c["file_path"]])
    )

    cap_aggs: dict[str, Any] = {}
    for cap, bucket in cap_buckets.items():
        agg = aggregate_prf1_micro_macro(bucket)
        em = compute_exact_match_accuracy(
            sum(1 for x in exact_counts[cap] if x), len(exact_counts[cap])
        )
        cap_aggs[cap] = {**agg, "repo_exact_match_accuracy": em}

    return {
        "split": split_label,
        "manifest_sha256s": manifest_hashes,
        "per_repository": per_repo,
        "capability_aggregates": cap_aggs,
        "ai_local_extractive_eval": {
            "total_prompts": len(prompt_results),
            "retrieval": {
                "mrr": compute_mrr(retrieval_pairs),
                "mean_recall_at_1": round(sum(r1_vals) / len(r1_vals), 4) if r1_vals else None,
                "mean_recall_at_3": round(sum(r3_vals) / len(r3_vals), 4) if r3_vals else None,
                "mean_recall_at_6": round(sum(r6_vals) / len(r6_vals), 4) if r6_vals else None,
                "answerable_n": len(r1_vals),
                "wilson_ci_note": wilson_ci_95(0, len(r1_vals), min_n=10)["reason"],
            },
            "citation_structural": {
                "evaluated_citations": total_c,
                "path_valid_count": path_ok,
                "line_range_valid_count": range_ok,
                "citation_path_validity": round(path_ok / total_c, 4) if total_c else None,
                "citation_line_range_validity": round(range_ok / total_c, 4) if total_c else None,
                "undefined_denominator": total_c == 0,
            },
            "abstention": compute_abstention_metrics(abstention_pairs),
            "prompt_injection": {
                "total": len(injection_checks),
                "passed": sum(1 for x in injection_checks if x["passed"]),
                "checks": injection_checks,
            },
            "prompts": prompt_results,
        },
    }


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    BUNDLE_DIR.mkdir(parents=True, exist_ok=True)
    started = datetime.now(UTC).isoformat()

    # 1. Dataset audit & immutability check
    prior_hashes = {
        "dev-public-sample-ts": _dir_hashes(ROOT / "tests/fixtures/public_sample_repo"),
        "val-py-fastapi-service": _dir_hashes(ROOT / "tests/benchmarks/repos/py_fastapi_service"),
        "val-ts-express-prisma": _dir_hashes(ROOT / "tests/benchmarks/repos/ts_express_prisma"),
        "val-js-mixed-controls": _dir_hashes(ROOT / "tests/benchmarks/repos/js_mixed_controls"),
        "heldout-py-clinical-ledger": _dir_hashes(
            ROOT / "tests/benchmarks/held_out/repos/heldout_py_clinical_ledger"
        ),
        "heldout-ts-logistics-hub": _dir_hashes(
            ROOT / "tests/benchmarks/held_out/repos/heldout_ts_logistics_hub"
        ),
        "heldout-js-clean-control": _dir_hashes(
            ROOT / "tests/benchmarks/held_out/repos/heldout_js_clean_control"
        ),
    }
    untouched_hashes = {
        "untouched-public-clsx-mit": _dir_hashes(
            ROOT / "tests/benchmarks/stage_11b7_untouched/repos/public_clsx_mit"
        ),
        "untouched-public-ms-mit": _dir_hashes(
            ROOT / "tests/benchmarks/stage_11b7_untouched/repos/public_ms_mit"
        ),
        "untouched-ts-py-microgrid": _dir_hashes(
            ROOT / "tests/benchmarks/stage_11b7_untouched/repos/untouched_ts_py_microgrid"
        ),
    }
    prior_set = {h for group in prior_hashes.values() for h in group.values()}
    overlaps = [
        {"dataset": ds, "file": fp, "sha256": h}
        for ds, group in untouched_hashes.items()
        for fp, h in group.items()
        if h in prior_set
    ]
    audit = {
        "timestamp_utc": started,
        "preserved_artifacts_sha256": {
            "DATASET_REGISTRY_v1": _sha256_file(ROOT / "docs/research/DATASET_REGISTRY.json"),
            "DATASET_REGISTRY_v2": _sha256_file(ROOT / "docs/research/DATASET_REGISTRY_V2.json"),
            "DATASET_REGISTRY_v3": _sha256_file(ROOT / "docs/research/DATASET_REGISTRY_V3.json"),
            "stage_11b6_SHA256SUMS": _sha256_file(STAGE_11B6_DIR / "SHA256SUMS.txt"),
        },
        "untouched_vs_prior_overlaps": overlaps,
        "zero_overlap_verified": len(overlaps) == 0,
        "untouched_file_hashes": untouched_hashes,
    }
    _write_json(BUNDLE_DIR / "dataset_audit_v3.json", audit)

    # 2. Development split (isolated)
    dev_dir = ROOT / "tests/fixtures/public_sample_repo"
    dev_idx = index_repository(dev_dir)
    dev_static = run_static_analysis(repo_root=dev_dir, indexed_files=dev_idx.files)
    dev_eps = extract_api_endpoints(repo_root=dev_dir, indexed_files=dev_idx.files)
    _write_json(
        BUNDLE_DIR / "development_results.json",
        {
            "split": "DEVELOPMENT",
            "dataset_id": "dev-public-sample-ts",
            "files_indexed": len(dev_idx.files),
            "nodes": len(dev_static.architecture_nodes),
            "edges": len(dev_static.architecture_edges),
            "endpoints": [
                {"method": e.http_method, "path": e.route_path, "handler": e.handler_name}
                for e in dev_eps
            ],
        },
    )

    # 3. Validation split
    _write_json(
        BUNDLE_DIR / "validation_results.json",
        {
            "split": "VALIDATION",
            "results": evaluate_existing_manifests(),
        },
    )

    # 4. Previously seen diagnostic suite (Before Stage 11B.6 vs After Stage 11B.7)
    before_ho = json.loads((STAGE_11B6_DIR / "held_out_results.json").read_text("utf-8"))
    before_ai = json.loads((STAGE_11B6_DIR / "ai_citation_review.json").read_text("utf-8"))
    after_diag = _evaluate_manifest_suite(
        DIAG_MANIFESTS_DIR,
        "PREVIOUSLY_SEEN_DIAGNOSTIC (Post-Remediation — Consumed During Stage 11B.7 Debugging)",
    )
    _write_json(
        BUNDLE_DIR / "diagnostic_before_after_results.json",
        {
            "note": (
                "Stage 11B.6 held-out repos were inspected during remediation; marked consumed."
            ),
            "stage_11b6_before": {
                "api_endpoints": before_ho["capability_aggregates"]["api_endpoints"]["micro"],
                "declared_dependencies_strict": before_ho["capability_aggregates"][
                    "declared_dependencies"
                ]["micro"],
                "tariffCalc_duplication_cards": 11,
                "abstention": before_ai["abstention_summary"],
                "total_citations_emitted": before_ai["citation_structural_summary"][
                    "evaluated_citations"
                ],
                "mrr": before_ai["retrieval_summary"]["mrr"]["value"],
            },
            "stage_11b7_after": after_diag,
        },
    )

    # 5. Fresh untouched held-out evaluation (frozen analyzers!)
    untouched = _evaluate_manifest_suite(
        UNTOUCHED_MANIFESTS_DIR,
        "UNTOUCHED_HELD_OUT (Evaluated Once After Stage 11B.7 Remediation Code Freeze)",
    )
    _write_json(BUNDLE_DIR / "untouched_held_out_results.json", untouched)

    # 6. Run log, manifest & checksums
    finished = datetime.now(UTC).isoformat()
    (BUNDLE_DIR / "run_log.txt").write_text(
        f"Stage 11B.7 started: {started}\nStage 11B.7 finished: {finished}\n"
        f"Untouched zero-overlap verified: {audit['zero_overlap_verified']}\n"
        "External LLM/SMTP/paid calls: 0\n",
        encoding="utf-8",
    )
    manifest = {
        "stage": "11B.7",
        "bundle_dir": BUNDLE_DIR.relative_to(ROOT).as_posix(),
        "git": _git_info(),
        "host": {
            "platform": platform.platform(),
            "python_version": sys.version.split()[0],
            "cpu_count": os.cpu_count(),
            "free_disk_bytes": shutil.disk_usage(ROOT).free,
        },
        "script_sha256s": {
            "scripts/evaluate_stage_11b7.py": _sha256_file(ROOT / "scripts/evaluate_stage_11b7.py"),
            "scripts/run_research_evaluation.py": _sha256_file(
                ROOT / "scripts/run_research_evaluation.py"
            ),
        },
        "external_calls": 0,
        "expenditure_ngn": 0,
    }
    _write_json(BUNDLE_DIR / "bundle_manifest.json", manifest)

    sum_lines = [
        f"{_sha256_file(p)}  {p.relative_to(BUNDLE_DIR).as_posix()}"
        for p in sorted(BUNDLE_DIR.rglob("*"))
        if p.is_file() and p.name != "SHA256SUMS.txt"
    ]
    (BUNDLE_DIR / "SHA256SUMS.txt").write_text("\n".join(sum_lines) + "\n", encoding="utf-8")
    print(f"STAGE_11B7_EVAL_OK bundle={BUNDLE_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
