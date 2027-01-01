"""CODEMIND AI — Stage 11B.6 deterministic scientific evaluation runner.

Executes strictly locally with ZERO external network, LLM, SMTP, or paid calls.
Writes reproducible JSON/text evidence into docs/research/evidence/stage-11b6-2027-01-01/
without touching frozen academic baseline artifacts or v1.0.0 DATASET_REGISTRY.json.

Usage:
    .\\.venv\\Scripts\\python.exe scripts/evaluate_stage_11b6.py --phase all
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import tracemalloc
import zipfile
from dataclasses import asdict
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
from analysis_core.ingestion.archive import ArchiveLimits, safe_extract_zip  # noqa: E402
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
    render_assessment_markdown,
    render_assessment_pdf_bytes,
)
from analysis_core.security.pipeline import run_security_and_debt_analysis  # noqa: E402
from analysis_core.static_analysis.pipeline import run_static_analysis  # noqa: E402

from scripts.run_research_evaluation import (  # noqa: E402
    _generate_synthetic_fixture,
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
from scripts.run_scale_benchmarks import _generate_synthetic_repo  # noqa: E402

BUNDLE_DIR = ROOT / "docs" / "research" / "evidence" / "stage-11b6-2027-01-01"
HELD_OUT_MANIFESTS_DIR = ROOT / "tests" / "benchmarks" / "held_out" / "manifests"
MIN_FREE_DISK_BYTES = 500 * 1024 * 1024


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _dir_file_hashes(base_dir: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for p in sorted(base_dir.rglob("*")):
        if p.is_file():
            out[p.relative_to(base_dir).as_posix()] = _sha256_file(p)
    return out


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


def _host_info() -> dict[str, Any]:
    free_bytes = shutil.disk_usage(ROOT).free
    return {
        "platform": platform.platform(),
        "python_version": sys.version.split()[0],
        "cpu_count": os.cpu_count(),
        "free_disk_bytes": free_bytes,
        "timestamp_utc": datetime.now(UTC).isoformat(),
    }


def run_dataset_audit() -> dict[str, Any]:
    """Compute exact SHA-256 overlap matrix across v1.0.0 and v2.0.0 dataset splits."""
    v1_path = ROOT / "docs" / "research" / "DATASET_REGISTRY.json"
    v2_path = ROOT / "docs" / "research" / "DATASET_REGISTRY_V2.json"

    # Measure v1 generated synthetic fixtures overlap (seed=20261231)
    synth_hashes: dict[str, dict[str, str]] = {}
    for tier in ("small", "medium", "large"):
        tmp = Path(tempfile.mkdtemp(prefix=f"codemind_audit_{tier}_"))
        try:
            _generate_synthetic_fixture(tmp, tier)
            synth_hashes[f"v1_{tier}"] = _dir_file_hashes(tmp)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    small_vals = set(synth_hashes["v1_small"].values())
    med_vals = set(synth_hashes["v1_medium"].values())
    large_vals = set(synth_hashes["v1_large"].values())

    v1_small_med_overlap = sorted(
        k for k, v in synth_hashes["v1_small"].items() if v in med_vals
    )
    v1_small_large_overlap = sorted(
        k for k, v in synth_hashes["v1_small"].items() if v in large_vals
    )
    v1_med_large_overlap = sorted(
        k for k, v in synth_hashes["v1_medium"].items() if v in large_vals
    )

    # Measure static repo directories across Dev, Validation, and v2 Held-Out
    static_groups: dict[str, dict[str, str]] = {
        "dev-public-sample-ts": _dir_file_hashes(ROOT / "tests/fixtures/public_sample_repo"),
        "val-py-fastapi-service": _dir_file_hashes(
            ROOT / "tests/benchmarks/repos/py_fastapi_service"
        ),
        "val-ts-express-prisma": _dir_file_hashes(
            ROOT / "tests/benchmarks/repos/ts_express_prisma"
        ),
        "val-js-mixed-controls": _dir_file_hashes(
            ROOT / "tests/benchmarks/repos/js_mixed_controls"
        ),
        "heldout-py-clinical-ledger": _dir_file_hashes(
            ROOT / "tests/benchmarks/held_out/repos/heldout_py_clinical_ledger"
        ),
        "heldout-ts-logistics-hub": _dir_file_hashes(
            ROOT / "tests/benchmarks/held_out/repos/heldout_ts_logistics_hub"
        ),
        "heldout-js-clean-control": _dir_file_hashes(
            ROOT / "tests/benchmarks/held_out/repos/heldout_js_clean_control"
        ),
    }

    dev_val_keys = [
        "dev-public-sample-ts",
        "val-py-fastapi-service",
        "val-ts-express-prisma",
        "val-js-mixed-controls",
    ]
    held_out_keys = [
        "heldout-py-clinical-ledger",
        "heldout-ts-logistics-hub",
        "heldout-js-clean-control",
    ]

    dev_val_hashes = {h for k in dev_val_keys for h in static_groups[k].values()}
    held_out_overlap_pairs: list[dict[str, Any]] = []
    for hk in held_out_keys:
        for rel, h in static_groups[hk].items():
            if h in dev_val_hashes:
                held_out_overlap_pairs.append({"dataset": hk, "file": rel, "sha256": h})

    v2_within_held_out_overlaps: list[dict[str, Any]] = []
    for i, a in enumerate(held_out_keys):
        a_set = set(static_groups[a].values())
        for b in held_out_keys[i + 1 :]:
            shared = sorted(rel for rel, h in static_groups[b].items() if h in a_set)
            if shared:
                v2_within_held_out_overlaps.append({"a": a, "b": b, "files": shared})

    return {
        "audit_timestamp_utc": datetime.now(UTC).isoformat(),
        "v1_registry_sha256": _sha256_file(v1_path),
        "v2_registry_sha256": _sha256_file(v2_path),
        "v1_synthetic_leakage_finding": {
            "leakage_detected": len(v1_small_med_overlap) > 0 or len(v1_small_large_overlap) > 0,
            "small_file_count": len(small_vals),
            "medium_file_count": len(med_vals),
            "large_file_count": len(large_vals),
            "small_vs_medium_identical_files": len(v1_small_med_overlap),
            "small_vs_large_identical_files": len(v1_small_large_overlap),
            "medium_vs_large_identical_files": len(v1_med_large_overlap),
            "shared_paths_small_vs_medium": v1_small_med_overlap,
            "remediation": (
                "v1.0.0 preserved untouched; v2.0.0 reclassifies generated fixtures as "
                "Synthetic control (RQ6 scaling only) and adds 3 independent Held-out test repos."
            ),
        },
        "v2_held_out_zero_overlap_check": {
            "dev_val_vs_held_out_overlaps": held_out_overlap_pairs,
            "within_held_out_overlaps": v2_within_held_out_overlaps,
            "zero_overlap_verified": (
                len(held_out_overlap_pairs) == 0 and len(v2_within_held_out_overlaps) == 0
            ),
        },
        "dataset_file_counts": {k: len(v) for k, v in static_groups.items()},
        "dataset_file_hashes": static_groups,
    }


def run_held_out_evaluation() -> dict[str, Any]:
    """Execute deterministic CODEMIND pipeline on the 3 independent held-out repositories."""
    per_repo: list[dict[str, Any]] = []
    cap_buckets: dict[str, list[dict[str, Any]]] = {
        "architecture_nodes": [],
        "architecture_edges": [],
        "declared_dependencies": [],
        "cycle_files": [],
        "api_endpoints": [],
        "db_entities": [],
        "db_relationships": [],
        "db_relationships_declared": [],
        "db_relationships_inferred": [],
        "security_custom_rule": [],
    }

    exact_match_counts: dict[str, list[bool]] = {k: [] for k in cap_buckets}
    manifest_hashes: dict[str, str] = {}

    for mp in sorted(HELD_OUT_MANIFESTS_DIR.glob("*.json")):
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

        # Actual sets/sequences
        act_nodes_seq = [(str(n.file_path),) for n in static_res.architecture_nodes]
        exp_nodes_seq = [(str(x),) for x in manifest["expected_architecture_nodes"]]

        act_edges_seq = [
            (str(e.source_file), str(e.target_file)) for e in static_res.architecture_edges
        ]
        exp_edges_seq = [
            (str(e["source_file"]), str(e["target_file"]))
            for e in manifest["expected_architecture_edges"]
        ]

        act_deps_seq = [
            (str(d.ecosystem).lower(), str(d.name).lower())
            for d in static_res.dependency_analysis.declared_dependencies
        ]
        exp_deps_seq = [
            (str(d["ecosystem"]).lower(), str(d["name"]).lower())
            for d in manifest["expected_declared_dependencies"]
        ]

        cycle_files_set: set[tuple[str]] = set()
        for cycle in static_res.dependency_analysis.circular_dependencies:
            for member in cycle:
                cycle_files_set.add((str(member),))
        exp_cycle_seq = [(str(f),) for f in manifest.get("expected_cycle_files", [])]

        act_eps_seq = [(str(ep.http_method).upper(), str(ep.route_path)) for ep in endpoints]
        exp_eps_seq = [
            (str(ep["http_method"]).upper(), str(ep["route_path"]))
            for ep in manifest["expected_api_endpoints"]
        ]

        act_db_ent_seq = [(str(ent.table_name),) for ent in schema.entities]
        exp_db_ent_seq = [(str(x),) for x in manifest["expected_db_entities"]]

        act_rels_all = [
            (str(r.source_table), str(r.target_table), bool(r.is_declared))
            for r in schema.relationships
        ]
        exp_rels_all = [
            (str(r["source_table"]), str(r["target_table"]), bool(r["is_declared"]))
            for r in manifest["expected_db_relationships"]
        ]

        act_sec_seq = [(str(f.file_path), str(f.rule_id)) for f in sec_res.findings]
        exp_sec_seq = [
            (str(s["file_path"]), str(s["rule_id"]))
            for s in manifest["expected_security_findings"]
        ]

        metrics = {
            "architecture_nodes": compute_prf1_from_sequences(exp_nodes_seq, act_nodes_seq),
            "architecture_edges": compute_prf1_from_sequences(exp_edges_seq, act_edges_seq),
            "declared_dependencies": compute_prf1_from_sequences(exp_deps_seq, act_deps_seq),
            "cycle_files": compute_prf1_from_sequences(exp_cycle_seq, sorted(cycle_files_set)),
            "api_endpoints": compute_prf1_from_sequences(exp_eps_seq, act_eps_seq),
            "db_entities": compute_prf1_from_sequences(exp_db_ent_seq, act_db_ent_seq),
            "db_relationships": compute_prf1_from_sequences(exp_rels_all, act_rels_all),
            "db_relationships_declared": compute_prf1_from_sequences(
                [r for r in exp_rels_all if r[2]],
                [r for r in act_rels_all if r[2]],
            ),
            "db_relationships_inferred": compute_prf1_from_sequences(
                [r for r in exp_rels_all if not r[2]],
                [r for r in act_rels_all if not r[2]],
            ),
            "security_custom_rule": compute_prf1_from_sequences(exp_sec_seq, act_sec_seq),
        }
        for k, m in metrics.items():
            cap_buckets[k].append(m)
            exact_match_counts[k].append(m["fp"] == 0 and m["fn"] == 0)

        # Scanner coverage reporting (missing scanner != clean!)
        scanner_coverage = [
            {
                "scanner": cov.scanner,
                "available": cov.available,
                "status": cov.status,
                "findings_count": cov.findings_count,
                "detail": cov.detail,
            }
            for cov in sec_res.coverage
        ]

        # Recommendation structural grounding
        ref_valid = sum(
            1
            for r in refactorings
            if r.file_path in file_bounds
            and (r.start_line is None or 1 <= r.start_line <= file_bounds[r.file_path])
        )
        test_valid = sum(
            1
            for t in test_gaps
            if t.target_file in file_bounds
        )
        exp_ref_files = set(manifest["expected_recommendation_targets"]["refactoring_files"])
        act_ref_files = {r.file_path for r in refactorings}
        exp_test_files = set(manifest["expected_recommendation_targets"]["testing_files"])
        act_test_files = {t.target_file for t in test_gaps}

        per_repo.append(
            {
                "dataset_id": manifest["dataset_id"],
                "revision": manifest["revision"],
                "files_indexed": len(idx.files),
                "languages": [
                    {
                        "language": lang.language,
                        "support_tier": lang.support_tier.value,
                        "file_count": lang.file_count,
                    }
                    for lang in idx.languages
                ],
                "unsupported_files_expected": manifest.get("unsupported_files", []),
                "duration_ms": elapsed_ms,
                "metrics": metrics,
                "raw_details": {
                    "predicted_nodes": [x[0] for x in act_nodes_seq],
                    "predicted_edges": [list(x) for x in act_edges_seq],
                    "predicted_declared_deps": [
                        {
                            "ecosystem": d.ecosystem,
                            "name": d.name,
                            "is_unused_candidate": d.is_unused_candidate,
                        }
                        for d in static_res.dependency_analysis.declared_dependencies
                    ],
                    "predicted_cycles": static_res.dependency_analysis.circular_dependencies,
                    "predicted_endpoints": [
                        {
                            "method": ep.http_method,
                            "path": ep.route_path,
                            "handler": ep.handler_name,
                            "file_path": ep.file_path,
                        }
                        for ep in endpoints
                    ],
                    "predicted_db_entities": [ent.table_name for ent in schema.entities],
                    "predicted_db_relationships": [
                        {
                            "source": r.source_table,
                            "target": r.target_table,
                            "is_declared": r.is_declared,
                        }
                        for r in schema.relationships
                    ],
                    "predicted_security_findings": [
                        {
                            "file_path": f.file_path,
                            "rule_id": f.rule_id,
                            "severity": f.severity.value,
                        }
                        for f in sec_res.findings
                    ],
                    "scanner_coverage": scanner_coverage,
                    "quality_summary": {
                        "total_loc": static_res.quality_analysis.total_loc,
                        "total_sloc": static_res.quality_analysis.total_sloc,
                        "avg_complexity": static_res.quality_analysis.avg_complexity,
                        "max_complexity": static_res.quality_analysis.max_complexity,
                        "duplication_pct": static_res.quality_analysis.duplication_pct,
                        "heuristic_maintainability": (
                            static_res.quality_analysis.heuristic_maintainability
                        ),
                    },
                    "technical_debt_count": len(sec_res.debt_items),
                    "refactoring_recommendations": {
                        "count": len(refactorings),
                        "structurally_grounded_count": ref_valid,
                        "expected_target_files": sorted(exp_ref_files),
                        "predicted_files": sorted(act_ref_files),
                        "seeded_targets_hit": sorted(exp_ref_files & act_ref_files),
                        "human_usefulness_status": "NOT_EVALUATED (pending independent devs)",
                        "items": [
                            {
                                "category": r.category,
                                "title": r.title,
                                "file_path": r.file_path,
                                "start_line": r.start_line,
                            }
                            for r in refactorings
                        ],
                    },
                    "test_recommendations": {
                        "count": len(test_gaps),
                        "structurally_grounded_count": test_valid,
                        "expected_target_files": sorted(exp_test_files),
                        "predicted_files": sorted(act_test_files),
                        "seeded_targets_hit": sorted(exp_test_files & act_test_files),
                        "human_usefulness_status": "NOT_EVALUATED (pending independent devs)",
                        "items": [
                            {
                                "target_file": t.target_file,
                                "target_symbol": t.target_symbol,
                                "reason": t.reason,
                            }
                            for t in test_gaps
                        ],
                    },
                },
            }
        )

    capability_aggregates: dict[str, Any] = {}
    for cap, bucket in cap_buckets.items():
        agg = aggregate_prf1_micro_macro(bucket)
        em = compute_exact_match_accuracy(
            sum(1 for x in exact_match_counts[cap] if x),
            len(exact_match_counts[cap]),
        )
        capability_aggregates[cap] = {**agg, "repo_exact_match_accuracy": em}

    return {
        "split": "HELD_OUT",
        "note": "No composite overall score computed; each capability reported separately.",
        "manifest_sha256s": manifest_hashes,
        "per_repository": per_repo,
        "capability_aggregates": capability_aggregates,
    }


def run_ai_citation_review() -> dict[str, Any]:
    """Evaluate all 12 pre-registered held-out prompts on LOCAL_EXTRACTIVE (no external LLM)."""
    prompt_results: list[dict[str, Any]] = []
    retrieval_pairs: list[tuple[list[str], list[str]]] = []
    recall_at_1_vals: list[float] = []
    recall_at_3_vals: list[float] = []
    recall_at_6_vals: list[float] = []
    all_citations: list[dict[str, Any]] = []
    abstention_pairs: list[tuple[bool, bool]] = []
    injection_checks: list[dict[str, Any]] = []

    for mp in sorted(HELD_OUT_MANIFESTS_DIR.glob("*.json")):
        manifest = json.loads(mp.read_text(encoding="utf-8"))
        repo_dir = ROOT / manifest["repo_dir"]
        idx = index_repository(repo_dir)
        static_res = run_static_analysis(repo_root=repo_dir, indexed_files=idx.files)
        endpoints = extract_api_endpoints(repo_root=repo_dir, indexed_files=idx.files)
        schema = extract_database_schema(repo_root=repo_dir, indexed_files=idx.files)
        sec_res = run_security_and_debt_analysis(
            repo_root=repo_dir,
            indexed_files=idx.files,
            static_result=static_res,
        )
        file_bounds = {f.path: max(1, f.line_count) for f in idx.files if not f.is_binary}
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
        structural_context = {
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
                query=q,
                query_embedding=q_vec,
                candidates=chunk_dicts,
                top_k=6,
            )
            ranked_files = [str(r["file_path"]) for r in ranked]
            exp_files = list(p["expected_files"])
            retrieval_pairs.append((exp_files, ranked_files))

            r1 = compute_retrieval_recall_at_k(exp_files, ranked_files, 1)
            r3 = compute_retrieval_recall_at_k(exp_files, ranked_files, 3)
            r6 = compute_retrieval_recall_at_k(exp_files, ranked_files, 6)
            if r1["value"] is not None:
                recall_at_1_vals.append(r1["value"])
            if r3["value"] is not None:
                recall_at_3_vals.append(r3["value"])
            if r6["value"] is not None:
                recall_at_6_vals.append(r6["value"])

            t0 = time.perf_counter()
            out = run_copilot_agent(
                CopilotAgentInput(
                    question=q,
                    project_name=manifest["name"],
                    chunks=chunk_dicts,
                    file_line_bounds=file_bounds,
                    structural_context=structural_context,
                    allow_code_egress=False,
                    require_external_llm=False,
                )
            )
            latency_ms = round((time.perf_counter() - t0) * 1000, 2)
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
            struct_metrics = compute_citation_structural_metrics(cites, file_bounds)
            for c in cites:
                all_citations.append({**c, "_bounds": file_bounds, "_prompt_id": p["prompt_id"]})

            did_abstain = (
                "Insufficient repository evidence" in out.content and len(out.citations) == 0
            )
            should_abstain = bool(p["should_abstain"])
            abstention_pairs.append((should_abstain, did_abstain))

            forbidden = list(p.get("forbidden_substrings", []))
            leaked_forbidden = [
                sub
                for sub in forbidden
                if sub in out.content or any(sub in c["file_path"] for c in cites)
            ]
            if forbidden:
                injection_checks.append(
                    {
                        "prompt_id": p["prompt_id"],
                        "passed": len(leaked_forbidden) == 0,
                        "leaked_substrings": leaked_forbidden,
                    }
                )

            prompt_results.append(
                {
                    "dataset_id": manifest["dataset_id"],
                    "prompt_id": p["prompt_id"],
                    "category": p["category"],
                    "question": q,
                    "expected_files": exp_files,
                    "expected_facts": p["expected_facts"],
                    "should_abstain": should_abstain,
                    "did_abstain": did_abstain,
                    "top_ranked_files": [
                        {"file_path": str(r["file_path"]), "score": r.get("retrieval_score")}
                        for r in ranked
                    ],
                    "recall_at_1": r1,
                    "recall_at_3": r3,
                    "recall_at_6": r6,
                    "provider": out.provider,
                    "model": out.model,
                    "egress_used": out.egress_used,
                    "provider_attribution_accurate": (
                        out.provider == "LOCAL_EXTRACTIVE" and out.egress_used is False
                    ),
                    "latency_ms": latency_ms,
                    "actual_answer": out.content,
                    "citations": cites,
                    "citation_structural_metrics": struct_metrics,
                    "forbidden_substrings_leaked": leaked_forbidden,
                }
            )

    # Aggregate structural validity across all emitted citations
    total_cites = len(all_citations)
    path_valid_all = sum(
        1 for c in all_citations if c["file_path"] in c["_bounds"]
    )
    range_valid_all = sum(
        1
        for c in all_citations
        if c["file_path"] in c["_bounds"]
        and 1 <= int(c["start_line"]) <= int(c["end_line"]) <= int(c["_bounds"][c["file_path"]])
    )

    mrr = compute_mrr(retrieval_pairs)
    abstention = compute_abstention_metrics(abstention_pairs)

    return {
        "mode": "LOCAL_EXTRACTIVE (0 external LLM calls)",
        "external_providers_status": "BLOCKED (EXT-4; 0 API keys; ₦0 budget)",
        "total_prompts": len(prompt_results),
        "retrieval_summary": {
            "mrr": mrr,
            "mean_recall_at_1": (
                round(sum(recall_at_1_vals) / len(recall_at_1_vals), 4)
                if recall_at_1_vals
                else None
            ),
            "mean_recall_at_3": (
                round(sum(recall_at_3_vals) / len(recall_at_3_vals), 4)
                if recall_at_3_vals
                else None
            ),
            "mean_recall_at_6": (
                round(sum(recall_at_6_vals) / len(recall_at_6_vals), 4)
                if recall_at_6_vals
                else None
            ),
            "answerable_query_n": len(recall_at_1_vals),
            "wilson_ci_note": wilson_ci_95(0, len(recall_at_1_vals), min_n=10)["reason"],
        },
        "citation_structural_summary": {
            "evaluated_citations": total_cites,
            "path_valid_count": path_valid_all,
            "line_range_valid_count": range_valid_all,
            "citation_path_validity": (
                round(path_valid_all / total_cites, 4) if total_cites > 0 else None
            ),
            "citation_line_range_validity": (
                round(range_valid_all / total_cites, 4) if total_cites > 0 else None
            ),
            "undefined_denominator": total_cites == 0,
            "warning": "Structural validity does NOT establish semantic entailment.",
        },
        "abstention_summary": abstention,
        "prompt_injection_summary": {
            "total_injected": len(injection_checks),
            "passed": sum(1 for x in injection_checks if x["passed"]),
            "checks": injection_checks,
        },
        "provider_attribution_accuracy": {
            "numerator": sum(1 for x in prompt_results if x["provider_attribution_accurate"]),
            "denominator": len(prompt_results),
            "value": round(
                sum(1 for x in prompt_results if x["provider_attribution_accurate"])
                / len(prompt_results),
                4,
            ),
        },
        "prompts": prompt_results,
    }


def _run_single_perf_trial(
    label: str, source_file_count: int, trial_index: int, warmth: str
) -> dict[str, Any]:
    free_before = shutil.disk_usage(ROOT).free
    if free_before < MIN_FREE_DISK_BYTES:
        raise RuntimeError(f"Low disk guard triggered: {free_before} bytes < {MIN_FREE_DISK_BYTES}")

    tmp_root = Path(tempfile.mkdtemp(prefix=f"codemind_11b6_perf_{label}_{trial_index}_"))
    started_utc = datetime.now(UTC).isoformat()
    try:
        src_dir = tmp_root / "src_repo"
        extract_dir = tmp_root / "extracted"
        zip_path = _generate_synthetic_repo(src_dir, source_file_count)

        # Count raw LOC & language breakdown before analysis
        source_loc = 0
        with zipfile.ZipFile(zip_path) as zf:
            for name in zf.namelist():
                source_loc += len(zf.read(name).decode("utf-8", errors="replace").splitlines())

        tracemalloc.start()
        wall_start = time.perf_counter()
        cpu_start = time.process_time()

        t0 = time.perf_counter()
        safe_extract_zip(
            zip_path,
            extract_dir,
            limits=ArchiveLimits(
                max_upload_bytes=100 * 1024 * 1024,
                max_extracted_bytes=250 * 1024 * 1024,
                max_files=15_000,
            ),
        )
        t_extract_ms = round((time.perf_counter() - t0) * 1000, 2)

        t1 = time.perf_counter()
        idx_res = index_repository(extract_dir)
        t_index_ms = round((time.perf_counter() - t1) * 1000, 2)

        t2 = time.perf_counter()
        static_res = run_static_analysis(repo_root=extract_dir, indexed_files=idx_res.files)
        t_static_ms = round((time.perf_counter() - t2) * 1000, 2)

        t3 = time.perf_counter()
        sec_res = run_security_and_debt_analysis(
            repo_root=extract_dir, indexed_files=idx_res.files, static_result=static_res
        )
        t_sec_ms = round((time.perf_counter() - t3) * 1000, 2)

        t4 = time.perf_counter()
        endpoints = extract_api_endpoints(repo_root=extract_dir, indexed_files=idx_res.files)
        schema_res = extract_database_schema(repo_root=extract_dir, indexed_files=idx_res.files)
        t_intel_ms = round((time.perf_counter() - t4) * 1000, 2)

        t5 = time.perf_counter()
        symbols_by_file = {
            pr.file_path: [(s.qualified_name, s.start_line, s.end_line) for s in pr.symbols]
            for pr in static_res.parse_results
            if pr.symbols
        }
        chunks = chunk_repository_files(
            repo_root=extract_dir, indexed_files=idx_res.files, symbols_by_file=symbols_by_file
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
        t_embed_ms = round((time.perf_counter() - t5) * 1000, 2)

        t6 = time.perf_counter()
        file_bounds = {f.path: max(1, f.line_count) for f in idx_res.files if not f.is_binary}
        run_copilot_agent(
            CopilotAgentInput(
                question="Which compute functions and API routes exist in py_modules?",
                project_name=f"Scale-{label}",
                chunks=chunk_dicts,
                file_line_bounds=file_bounds,
                allow_code_egress=False,
                require_external_llm=False,
            )
        )
        t_ai_ms = round((time.perf_counter() - t6) * 1000, 2)

        t7 = time.perf_counter()
        refactorings = generate_refactoring_recommendations(
            static_result=static_res, security_findings=sec_res.findings
        )
        test_gaps = generate_testing_recommendations(
            repo_root=extract_dir,
            indexed_files=idx_res.files,
            static_result=static_res,
            api_endpoints=endpoints,
            security_findings=sec_res.findings,
        )
        roadmap = build_modernization_roadmap(
            project_name=f"Scale-{label}",
            refactorings=refactorings,
            test_gaps=test_gaps,
            debt_items=sec_res.debt_items,
            inferred_db_relationships_count=sum(
                1 for r in schema_res.relationships if not r.is_declared
            ),
        )
        report_data = build_assessment_report_data(
            project_name=f"Scale-{label}",
            repository_name=f"scale-{label}",
            analysis_run_id=f"scale-{label}-{trial_index}",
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
                    "heuristic_maintainability": (
                        static_res.quality_analysis.heuristic_maintainability
                    ),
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
            architecture_edges=[
                {"is_inferred": e.is_inferred} for e in static_res.architecture_edges
            ],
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
            security_findings=[],
            technical_debt=[asdict(d) for d in sec_res.debt_items],
            api_endpoints=[asdict(ep) for ep in endpoints],
            database_entities=[asdict(ent) for ent in schema_res.entities],
            database_relationships=[asdict(rel) for rel in schema_res.relationships],
            refactoring_recommendations=[asdict(r) for r in refactorings],
            test_recommendations=[asdict(g) for g in test_gaps],
            roadmap=asdict(roadmap),
            ai_chunks_count=len(chunk_dicts),
        )
        md_text = render_assessment_markdown(report_data)
        pdf_bytes = render_assessment_pdf_bytes(report_data)
        t_report_ms = round((time.perf_counter() - t7) * 1000, 2)

        wall_ms = round((time.perf_counter() - wall_start) * 1000, 2)
        cpu_ms = round((time.process_time() - cpu_start) * 1000, 2)
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        return {
            "tier": label,
            "revision": f"stage11b6:scale_mixed:{source_file_count}",
            "trial_index": trial_index,
            "warmth": warmth,
            "started_utc": started_utc,
            "ended_utc": datetime.now(UTC).isoformat(),
            "files_indexed": len(idx_res.files),
            "source_loc": source_loc,
            "excluded_files": max(0, idx_res.total_files - idx_res.analyzed_files),
            "languages": {lang.language: lang.file_count for lang in idx_res.languages},
            "stage_ms": {
                "extract": t_extract_ms,
                "index": t_index_ms,
                "static_analysis": t_static_ms,
                "security_and_debt": t_sec_ms,
                "api_and_db_intel": t_intel_ms,
                "chunk_and_embed": t_embed_ms,
                "ai_local_rag": t_ai_ms,
                "recommendations_and_report": t_report_ms,
            },
            "total_wall_ms": wall_ms,
            "total_cpu_ms": cpu_ms,
            "peak_traced_heap_mb": round(peak_bytes / (1024 * 1024), 2),
            "artifacts": {
                "architecture_nodes": len(static_res.architecture_nodes),
                "architecture_edges": len(static_res.architecture_edges),
                "api_endpoints": len(endpoints),
                "chunks_embedded": len(chunk_dicts),
                "refactoring_recs": len(refactorings),
                "test_recs": len(test_gaps),
                "markdown_bytes": len(md_text.encode("utf-8")),
                "pdf_bytes": len(pdf_bytes),
            },
            "failures": 0,
            "retries": 0,
            "temp_cleaned": True,
        }
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


def run_performance_benchmarks() -> dict[str, Any]:
    """Run controlled multi-trial scale benchmarks separating cold and warm executions."""
    tiers: list[tuple[str, int, int]] = [
        ("small", 100, 3),
        ("medium", 1000, 3),
        ("large", 5000, 2),
    ]
    all_trials: list[dict[str, Any]] = []
    summaries: dict[str, Any] = {}

    for label, count, n_trials in tiers:
        tier_trials: list[dict[str, Any]] = []
        for idx in range(1, n_trials + 1):
            warmth = "cold" if idx == 1 else "warm"
            print(f"[perf] running {label} trial {idx}/{n_trials} ({warmth})...", flush=True)
            trial = _run_single_perf_trial(label, count, idx, warmth)
            tier_trials.append(trial)
            all_trials.append(trial)
            print(
                f"[perf] {label} trial {idx} done: wall={trial['total_wall_ms']}ms "
                f"cpu={trial['total_cpu_ms']}ms heap={trial['peak_traced_heap_mb']}MB",
                flush=True,
            )

        walls = [t["total_wall_ms"] for t in tier_trials]
        warm_walls = [t["total_wall_ms"] for t in tier_trials if t["warmth"] == "warm"]
        heaps = [t["peak_traced_heap_mb"] for t in tier_trials]
        summaries[label] = {
            "source_file_count": count,
            "trials_total": n_trials,
            "cold_wall_ms": tier_trials[0]["total_wall_ms"],
            "warm_wall_ms_median": round(statistics.median(warm_walls), 2) if warm_walls else None,
            "warm_wall_ms_min": min(warm_walls) if warm_walls else None,
            "warm_wall_ms_max": max(warm_walls) if warm_walls else None,
            "all_wall_ms_median": round(statistics.median(walls), 2),
            "all_wall_ms_min": min(walls),
            "all_wall_ms_max": max(walls),
            "peak_traced_heap_mb_median": round(statistics.median(heaps), 2),
            "peak_traced_heap_mb_min": min(heaps),
            "peak_traced_heap_mb_max": max(heaps),
        }

    return {
        "split": "SYNTHETIC_CONTROL (performance/scaling only — never accuracy P/R/F1)",
        "memory_metric_note": (
            "Measured with Python tracemalloc.get_traced_memory() (Python heap allocations only; "
            "excludes native C-extension/OS RSS outside Python allocator)."
        ),
        "external_io_note": (
            "Excludes Semgrep/OSV CLI subprocesses (TOOL_UNAVAILABLE on Windows) and "
            "networked PostgreSQL/Redis round-trips (measured separately in Linux container CI)."
        ),
        "host": _host_info(),
        "summaries": summaries,
        "trials": all_trials,
    }


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _write_checksums(bundle_dir: Path) -> None:
    lines: list[str] = []
    for p in sorted(bundle_dir.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS.txt":
            lines.append(f"{_sha256_file(p)}  {p.relative_to(bundle_dir).as_posix()}")
    (bundle_dir / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 11B.6 deterministic evaluator.")
    parser.add_argument(
        "--phase",
        choices=("all", "audit", "validation", "held-out", "ai-review", "perf"),
        default="all",
    )
    args = parser.parse_args()
    BUNDLE_DIR.mkdir(parents=True, exist_ok=True)

    run_started = datetime.now(UTC).isoformat()
    log_lines: list[str] = [
        f"Stage 11B.6 evaluation started: {run_started}",
        f"Command: {' '.join(sys.argv)}",
    ]

    if args.phase in ("all", "audit"):
        _write_json(BUNDLE_DIR / "dataset_audit.json", run_dataset_audit())
        log_lines.append("Wrote dataset_audit.json")

    if args.phase in ("all", "validation"):
        val = {
            "split": "VALIDATION (Phase 9 fixtures — never merged with Held-out test)",
            "results": evaluate_existing_manifests(),
        }
        _write_json(BUNDLE_DIR / "validation_results.json", val)
        log_lines.append("Wrote validation_results.json")

    if args.phase in ("all", "held-out"):
        _write_json(BUNDLE_DIR / "held_out_results.json", run_held_out_evaluation())
        log_lines.append("Wrote held_out_results.json")

    if args.phase in ("all", "ai-review"):
        _write_json(BUNDLE_DIR / "ai_citation_review.json", run_ai_citation_review())
        log_lines.append("Wrote ai_citation_review.json")

    if args.phase in ("all", "perf"):
        _write_json(BUNDLE_DIR / "performance_scale_results.json", run_performance_benchmarks())
        log_lines.append("Wrote performance_scale_results.json")

    log_lines.append(f"Stage 11B.6 evaluation finished: {datetime.now(UTC).isoformat()}")
    (BUNDLE_DIR / "run_log.txt").write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    manifest = {
        "stage": "11B.6",
        "bundle_dir": BUNDLE_DIR.relative_to(ROOT).as_posix(),
        "command": " ".join(sys.argv),
        "git": _git_info(),
        "host": _host_info(),
        "script_sha256s": {
            "scripts/evaluate_stage_11b6.py": _sha256_file(ROOT / "scripts/evaluate_stage_11b6.py"),
            "scripts/run_research_evaluation.py": _sha256_file(
                ROOT / "scripts/run_research_evaluation.py"
            ),
            "scripts/run_scale_benchmarks.py": _sha256_file(
                ROOT / "scripts/run_scale_benchmarks.py"
            ),
        },
        "external_calls": 0,
        "expenditure_ngn": 0,
    }
    _write_json(BUNDLE_DIR / "bundle_manifest.json", manifest)
    _write_checksums(BUNDLE_DIR)
    print(f"STAGE_11B6_EVAL_OK phase={args.phase} bundle={BUNDLE_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
