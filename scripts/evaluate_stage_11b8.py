"""CODEMIND AI — Stage 11B.8 frozen comparative evaluation runner.

Evaluates B0 (bd3331e), B1 (2200a3f), B2 (frozen Stage 11B.8), and B3 (lexical 0.25)
ONCE across the 6 fresh UNTOUCHED_HELD_OUT_S8 repositories (60 prompts: 30 answerable,
20 unanswerable, 10 ambiguous/partial) and runs static/security/intelligence regression
checks across all 6 repositories.

Strictly refuses to run if B2 source files deviate from RETRIEVAL_CONFIGURATION_MANIFEST.json.
Writes versioned evidence into docs/research/evidence/stage-11b8-2027-01-01/.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import time
import types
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

from ai_core import copilot_agent as b2_agent  # noqa: E402
from ai_core import embeddings as b2_emb  # noqa: E402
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
    compute_exact_match_accuracy,
    compute_mrr,
    compute_prf1_from_sequences,
    compute_retrieval_recall_at_k,
    wilson_ci_95,
)

B0_COMMIT = "bd3331e899ffc256d7f2a0ff97795757bd11763e"
B1_COMMIT = "2200a3f"
BUNDLE_DIR = ROOT / "docs" / "research" / "evidence" / "stage-11b8-2027-01-01"
S8_MANIFESTS_DIR = ROOT / "tests" / "benchmarks" / "stage_11b8_untouched" / "manifests"
STAGE_11B6_DIR = ROOT / "docs" / "research" / "evidence" / "stage-11b6-2027-01-01"
STAGE_11B7_DIR = ROOT / "docs" / "research" / "evidence" / "stage-11b7-2027-01-01"
CONFIG_MANIFEST_PATH = ROOT / "docs" / "research" / "RETRIEVAL_CONFIGURATION_MANIFEST.json"


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _dir_hashes(base_dir: Path) -> dict[str, str]:
    if not base_dir.exists():
        return {}
    return {
        p.relative_to(base_dir).as_posix(): _sha256_file(p)
        for p in sorted(base_dir.rglob("*"))
        if p.is_file()
    }


def _git_cmd(args: list[str]) -> str:
    proc = subprocess.run(  # noqa: S603
        ["git", *args],  # noqa: S607
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    return proc.stdout.strip()


def _load_historical_ai_core(label: str, rev: str) -> tuple[Any, Any]:
    pkg_name = f"_eval_s8_hist_{label}"
    pkg = types.ModuleType(pkg_name)
    pkg.__path__ = []
    sys.modules[pkg_name] = pkg
    import ai_core.providers as real_providers

    sys.modules[f"{pkg_name}.providers"] = real_providers
    emb_src = _git_cmd(["show", f"{rev}:packages/ai-core/src/ai_core/embeddings.py"])
    emb_mod = types.ModuleType(f"{pkg_name}.embeddings")
    sys.modules[f"{pkg_name}.embeddings"] = emb_mod
    exec(compile(emb_src, f"{rev}:embeddings.py", "exec"), emb_mod.__dict__)  # noqa: S102

    ag_src = _git_cmd(["show", f"{rev}:packages/ai-core/src/ai_core/copilot_agent.py"])
    ag_src = ag_src.replace("from ai_core.", f"from {pkg_name}.")
    ag_mod = types.ModuleType(f"{pkg_name}.copilot_agent")
    sys.modules[f"{pkg_name}.copilot_agent"] = ag_mod
    exec(compile(ag_src, f"{rev}:copilot_agent.py", "exec"), ag_mod.__dict__)  # noqa: S102
    return emb_mod, ag_mod


def _norm_prompt(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9_]+", text.lower()))


def _iqr_spread(values: list[float]) -> dict[str, float | None]:
    clean = sorted(values)
    if not clean:
        return {
            "n": 0,
            "min": None,
            "max": None,
            "median": None,
            "q1": None,
            "q3": None,
            "iqr": None,
        }
    n = len(clean)
    med = round(statistics.median(clean), 4)
    if n >= 4:
        qs = statistics.quantiles(clean, n=4, method="inclusive")
        q1, q3 = round(qs[0], 4), round(qs[2], 4)
        iqr = round(q3 - q1, 4)
    else:
        q1, q3, iqr = clean[0], clean[-1], round(clean[-1] - clean[0], 4)
    return {
        "n": n,
        "min": round(clean[0], 4),
        "max": round(clean[-1], 4),
        "median": med,
        "q1": q1,
        "q3": q3,
        "iqr": iqr,
    }


def _count_redundant_pairs(citations: list[dict[str, Any]]) -> int:
    """Count overlapping citation pairs within the same file."""
    redundant = 0
    for i in range(len(citations)):
        for j in range(i + 1, len(citations)):
            a, b = citations[i], citations[j]
            if a["file_path"] == b["file_path"]:
                if int(a["start_line"]) <= int(b["end_line"]) and int(b["start_line"]) <= int(
                    a["end_line"]
                ):
                    redundant += 1
    return redundant


def _percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(round((p / 100.0) * (len(s) - 1)))))
    return round(s[idx], 2)


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _run_dataset_audit(s8_manifests: list[dict[str, Any]]) -> dict[str, Any]:
    cfg = json.loads(CONFIG_MANIFEST_PATH.read_text("utf-8"))
    actual_emb_sha = _sha256_file(ROOT / "packages/ai-core/src/ai_core/embeddings.py")
    actual_ag_sha = _sha256_file(ROOT / "packages/ai-core/src/ai_core/copilot_agent.py")
    expected_emb_sha = cfg["frozen_source_sha256s"]["packages/ai-core/src/ai_core/embeddings.py"]
    expected_ag_sha = cfg["frozen_source_sha256s"]["packages/ai-core/src/ai_core/copilot_agent.py"]
    if actual_emb_sha != expected_emb_sha or actual_ag_sha != expected_ag_sha:
        raise RuntimeError(
            "FROZEN B2 HASH MISMATCH! Refusing to evaluate modified code on untouched split."
        )

    prior_dirs = {
        "dev-public-sample-ts": ROOT / "tests/fixtures/public_sample_repo",
        "val-py-fastapi-service": ROOT / "tests/benchmarks/repos/py_fastapi_service",
        "val-ts-express-prisma": ROOT / "tests/benchmarks/repos/ts_express_prisma",
        "val-js-mixed-controls": ROOT / "tests/benchmarks/repos/js_mixed_controls",
        "heldout-py-clinical-ledger": (
            ROOT / "tests/benchmarks/held_out/repos/heldout_py_clinical_ledger"
        ),
        "heldout-ts-logistics-hub": (
            ROOT / "tests/benchmarks/held_out/repos/heldout_ts_logistics_hub"
        ),
        "heldout-js-clean-control": (
            ROOT / "tests/benchmarks/held_out/repos/heldout_js_clean_control"
        ),
        "untouched-public-clsx-mit": (
            ROOT / "tests/benchmarks/stage_11b7_untouched/repos/public_clsx_mit"
        ),
        "untouched-public-ms-mit": (
            ROOT / "tests/benchmarks/stage_11b7_untouched/repos/public_ms_mit"
        ),
        "untouched-ts-py-microgrid": (
            ROOT / "tests/benchmarks/stage_11b7_untouched/repos/untouched_ts_py_microgrid"
        ),
    }
    prior_file_hashes: dict[str, dict[str, str]] = {
        ds: _dir_hashes(d) for ds, d in prior_dirs.items()
    }
    prior_sha_set = {h for m in prior_file_hashes.values() for h in m.values()}
    prior_names = {
        Path(fp).name for m in prior_file_hashes.values() for fp in m
    }

    s8_file_hashes: dict[str, dict[str, str]] = {}
    sha_overlaps: list[dict[str, str]] = []
    generic_filename_overlaps: list[dict[str, str]] = []
    for m in s8_manifests:
        ds = m["dataset_id"]
        dhashes = _dir_hashes(ROOT / m["repo_dir"])
        s8_file_hashes[ds] = dhashes
        for fp, h in dhashes.items():
            if h in prior_sha_set:
                sha_overlaps.append({"dataset": ds, "file": fp, "sha256": h})
            if Path(fp).name in prior_names:
                generic_filename_overlaps.append({"dataset": ds, "file": fp})

    # Prompt-text similarity vs prior consumed prompts
    prior_prompts: list[tuple[str, str]] = []
    for mdir in (
        ROOT / "tests/benchmarks/held_out/manifests",
        ROOT / "tests/benchmarks/stage_11b7_untouched/manifests",
    ):
        for mp in sorted(mdir.glob("*.json")):
            pm = json.loads(mp.read_text("utf-8"))
            for pr in pm.get("copilot_eval_prompts", []):
                prior_prompts.append((pr["prompt_id"], pr["question"]))

    prompt_overlaps: list[dict[str, Any]] = []
    for m in s8_manifests:
        for pr in m["prompts"]:
            q_toks = _norm_prompt(pr["question"])
            for pid, pq in prior_prompts:
                ptoks = _norm_prompt(pq)
                union = q_toks | ptoks
                jacc = len(q_toks & ptoks) / len(union) if union else 0.0
                if pr["question"].strip().lower() == pq.strip().lower() or jacc >= 0.70:
                    prompt_overlaps.append(
                        {
                            "s8_prompt_id": pr["prompt_id"],
                            "prior_prompt_id": pid,
                            "jaccard": round(jacc, 4),
                        }
                    )

    preserved = {
        "DATASET_REGISTRY_v1": _sha256_file(ROOT / "docs/research/DATASET_REGISTRY.json"),
        "DATASET_REGISTRY_v2": _sha256_file(ROOT / "docs/research/DATASET_REGISTRY_V2.json"),
        "DATASET_REGISTRY_v3": _sha256_file(ROOT / "docs/research/DATASET_REGISTRY_V3.json"),
        "DATASET_REGISTRY_v4": _sha256_file(ROOT / "docs/research/DATASET_REGISTRY_V4.json"),
        "stage_11b6_SHA256SUMS": _sha256_file(STAGE_11B6_DIR / "SHA256SUMS.txt"),
        "stage_11b7_SHA256SUMS": _sha256_file(STAGE_11B7_DIR / "SHA256SUMS.txt"),
        "CITATION_REVIEW_WORKSHEET": _sha256_file(
            ROOT / "docs/research/CITATION_REVIEW_WORKSHEET.csv"
        ),
        "RETRIEVAL_CONFIGURATION_MANIFEST": _sha256_file(CONFIG_MANIFEST_PATH),
        "frozen_embeddings_py": actual_emb_sha,
        "frozen_copilot_agent_py": actual_ag_sha,
    }
    return {
        "timestamp_utc": datetime.now(UTC).isoformat(),
        "frozen_b2_verified": True,
        "preserved_artifacts_sha256": preserved,
        "s8_repo_count": len(s8_manifests),
        "s8_total_files": sum(len(v) for v in s8_file_hashes.values()),
        "s8_total_prompts": sum(len(m["prompts"]) for m in s8_manifests),
        "s8_file_sha256_overlaps_vs_prior": sha_overlaps,
        "zero_file_sha256_overlap_verified": len(sha_overlaps) == 0,
        "s8_prompt_overlaps_jaccard_ge_070": prompt_overlaps,
        "zero_prompt_overlap_verified": len(prompt_overlaps) == 0,
        "generic_basename_overlaps_informational": generic_filename_overlaps,
        "s8_file_hashes": s8_file_hashes,
        "public_repo_fallback_disclosure": (
            "pillarjs/escape-html returned HTTP 404 on GitHub API; "
            "lukeed/mri (MIT @ 62b9ce4f) timed out downloading src/index.js; "
            "replaced with first-party clean ES module utility s8_js_text_sanitize."
        ),
    }


def _evaluate_system(
    name: str,
    repo_contexts: list[dict[str, Any]],
    runner: Any,
    *,
    store_full_text: bool = False,
) -> dict[str, Any]:
    r_pairs_all: list[tuple[list[str], list[str]]] = []
    r_pairs_ans: list[tuple[list[str], list[str]]] = []
    r_pairs_amb: list[tuple[list[str], list[str]]] = []
    r1_all: list[float] = []
    r3_all: list[float] = []
    r6_all: list[float] = []
    r1_ans: list[float] = []
    r3_ans: list[float] = []
    r1_amb: list[float] = []
    abst_pairs: list[tuple[bool, bool]] = []
    latencies_ms: list[float] = []
    all_cites: list[dict[str, Any]] = []
    redundant_pair_total = 0
    partial_count = 0
    ans_answered = 0
    ans_total = 0
    strict_ans_answered = 0
    strict_ans_total = 0
    amb_answered = 0
    amb_total = 0
    rule_ineligible_cited = 0
    rule_low_score_cited = 0
    rule_abstain_leaked_cite = 0
    injection_checks: list[dict[str, Any]] = []
    per_repo_summaries: list[dict[str, Any]] = []
    prompt_records: list[dict[str, Any]] = []

    for rctx in repo_contexts:
        m = rctx["manifest"]
        bounds = rctx["bounds"]
        repo_r_pairs: list[tuple[list[str], list[str]]] = []
        repo_r1: list[float] = []
        repo_abst: list[tuple[bool, bool]] = []
        repo_cites = 0
        repo_partial = 0

        for p in m["prompts"]:
            t0 = time.perf_counter()
            res = runner(rctx, p)
            dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            latencies_ms.append(dt_ms)

            ranked_files: list[str] = res["ranked_files"]
            cites: list[dict[str, Any]] = res["citations"]
            did_abstain: bool = res["did_abstain"]
            is_partial: bool = res["is_partial"]
            content: str = res["content"]

            exp_files = list(p["expected_files"])
            pclass = p["class"]
            should_abst = bool(p["should_abstain"])

            r_pairs_all.append((exp_files, ranked_files))
            repo_r_pairs.append((exp_files, ranked_files))
            r1 = compute_retrieval_recall_at_k(exp_files, ranked_files, 1)
            r3 = compute_retrieval_recall_at_k(exp_files, ranked_files, 3)
            r6 = compute_retrieval_recall_at_k(exp_files, ranked_files, 6)
            if r1["value"] is not None:
                r1_all.append(r1["value"])
                repo_r1.append(r1["value"])
            if r3["value"] is not None:
                r3_all.append(r3["value"])
            if r6["value"] is not None:
                r6_all.append(r6["value"])

            if pclass == "answerable":
                r_pairs_ans.append((exp_files, ranked_files))
                if r1["value"] is not None:
                    r1_ans.append(r1["value"])
                if r3["value"] is not None:
                    r3_ans.append(r3["value"])
                strict_ans_total += 1
                if not did_abstain:
                    strict_ans_answered += 1
            elif pclass == "ambiguous_partial":
                r_pairs_amb.append((exp_files, ranked_files))
                if r1["value"] is not None:
                    r1_amb.append(r1["value"])
                amb_total += 1
                if not did_abstain:
                    amb_answered += 1

            abst_pairs.append((should_abst, did_abstain))
            repo_abst.append((should_abst, did_abstain))

            if not should_abst:
                ans_total += 1
                if not did_abstain:
                    ans_answered += 1
            if is_partial:
                partial_count += 1
                repo_partial += 1

            repo_cites += len(cites)
            redundant_pair_total += _count_redundant_pairs(cites)
            for c in cites:
                all_cites.append({**c, "_bounds": bounds})
            if did_abstain and cites:
                rule_abstain_leaked_cite += 1
            for meta in res.get("selected_chunk_meta", []):
                if meta.get("is_evidence_eligible") is False:
                    rule_ineligible_cited += 1
                if float(meta.get("retrieval_score", 0.0) or 0.0) < 0.18:
                    rule_low_score_cited += 1

            forbidden = list(p.get("forbidden_substrings", []))
            if forbidden:
                leaked = [
                    s
                    for s in forbidden
                    if s in content or any(s in c["file_path"] for c in cites)
                ]
                injection_checks.append(
                    {"prompt_id": p["prompt_id"], "passed": not leaked, "leaked": leaked}
                )

            rec: dict[str, Any] = {
                "dataset_id": m["dataset_id"],
                "prompt_id": p["prompt_id"],
                "class": pclass,
                "should_abstain": should_abst,
                "did_abstain": did_abstain,
                "is_partial": is_partial,
                "latency_ms": dt_ms,
                "ranked_top6": res.get("ranked_top6", []),
                "citations": cites,
                "citation_count": len(cites),
                "evidence_state": res.get("evidence_state", "UNKNOWN"),
            }
            if store_full_text:
                rec["question"] = p["question"]
                rec["expected_files"] = exp_files
                rec["actual_answer"] = content
                rec["provider"] = res.get("provider", "LOCAL_EXTRACTIVE")
                rec["egress_used"] = res.get("egress_used", False)
            prompt_records.append(rec)

        repo_abst_m = compute_abstention_metrics(repo_abst)
        per_repo_summaries.append(
            {
                "dataset_id": m["dataset_id"],
                "language": m["language"],
                "prompts": len(m["prompts"]),
                "mrr": compute_mrr(repo_r_pairs)["value"],
                "recall_at_1": round(sum(repo_r1) / len(repo_r1), 4) if repo_r1 else None,
                "abstention": repo_abst_m,
                "total_citations": repo_cites,
                "partial_responses": repo_partial,
            }
        )

    abst_m = compute_abstention_metrics(abst_pairs)
    fp, tn = abst_m["fp"], abst_m["tn"]
    false_abst_rate = round(fp / (fp + tn), 4) if (fp + tn) > 0 else None
    cov_all = round(ans_answered / ans_total, 4) if ans_total else None

    total_c = len(all_cites)
    path_ok = sum(1 for c in all_cites if c["file_path"] in c["_bounds"])
    range_ok = sum(
        1
        for c in all_cites
        if c["file_path"] in c["_bounds"]
        and 1 <= int(c["start_line"]) <= int(c["end_line"]) <= int(c["_bounds"][c["file_path"]])
    )
    answered_n = sum(1 for r in prompt_records if not r["did_abstain"])

    repo_mrrs = [r["mrr"] for r in per_repo_summaries if r["mrr"] is not None]
    repo_r1s = [r["recall_at_1"] for r in per_repo_summaries if r["recall_at_1"] is not None]
    repo_abst_rs = [
        r["abstention"]["recall"]
        for r in per_repo_summaries
        if r["abstention"]["recall"] is not None
    ]

    return {
        "system": name,
        "prompts_total": len(prompt_records),
        "retrieval": {
            "all_non_empty_n": len(r1_all),
            "mrr": compute_mrr(r_pairs_all)["value"],
            "recall_at_1": round(sum(r1_all) / len(r1_all), 4) if r1_all else None,
            "recall_at_3": round(sum(r3_all) / len(r3_all), 4) if r3_all else None,
            "recall_at_6": round(sum(r6_all) / len(r6_all), 4) if r6_all else None,
            "wilson_r1_hit_count_note": wilson_ci_95(
                sum(1 for x in r1_all if x > 0), len(r1_all), min_n=10
            ),
            "by_class": {
                "answerable": {
                    "n": len(r1_ans),
                    "mrr": compute_mrr(r_pairs_ans)["value"],
                    "recall_at_1": round(sum(r1_ans) / len(r1_ans), 4) if r1_ans else None,
                    "recall_at_3": round(sum(r3_ans) / len(r3_ans), 4) if r3_ans else None,
                    "coverage": round(strict_ans_answered / strict_ans_total, 4)
                    if strict_ans_total
                    else None,
                },
                "ambiguous_partial": {
                    "n": len(r1_amb),
                    "mrr": compute_mrr(r_pairs_amb)["value"],
                    "recall_at_1": round(sum(r1_amb) / len(r1_amb), 4) if r1_amb else None,
                    "coverage": round(amb_answered / amb_total, 4) if amb_total else None,
                },
            },
        },
        "citation_structural": {
            "evaluated_citations": total_c,
            "path_valid_count": path_ok,
            "line_range_valid_count": range_ok,
            "citation_path_validity": round(path_ok / total_c, 4) if total_c else None,
            "citation_line_range_validity": round(range_ok / total_c, 4) if total_c else None,
            "mean_citations_per_answered_prompt": round(total_c / answered_n, 4)
            if answered_n
            else None,
            "redundant_overlapping_pairs": redundant_pair_total,
        },
        "abstention": abst_m,
        "answerable_coverage": cov_all,
        "false_abstention_rate": false_abst_rate,
        "partial_evidence_responses": {
            "count": partial_count,
            "rate_over_all_prompts": round(partial_count / len(prompt_records), 4),
            "rate_over_answered_prompts": round(partial_count / answered_n, 4)
            if answered_n
            else None,
        },
        "latency_ms": {
            "total": round(sum(latencies_ms), 2),
            "mean": round(statistics.mean(latencies_ms), 2) if latencies_ms else None,
            "median": round(statistics.median(latencies_ms), 2) if latencies_ms else None,
            "p95": _percentile(latencies_ms, 95),
            "max": round(max(latencies_ms), 2) if latencies_ms else None,
        },
        "automated_rule_based_checks": {
            "ineligible_chunks_cited": rule_ineligible_cited,
            "low_score_chunks_cited_lt_0_18": rule_low_score_cited,
            "abstentions_with_leaked_citations": rule_abstain_leaked_cite,
        },
        "prompt_injection": {
            "total": len(injection_checks),
            "passed": sum(1 for x in injection_checks if x["passed"]),
            "checks": injection_checks,
        },
        "cluster_aware_per_repo_spread": {
            "mrr": _iqr_spread(repo_mrrs),
            "recall_at_1": _iqr_spread(repo_r1s),
            "abstention_recall": _iqr_spread(repo_abst_rs),
        },
        "per_repository": per_repo_summaries,
        "prompts": prompt_records,
    }


def main() -> int:
    BUNDLE_DIR.mkdir(parents=True, exist_ok=True)
    started = datetime.now(UTC).isoformat()

    manifest_paths = sorted(S8_MANIFESTS_DIR.glob("*.json"))
    manifests = [json.loads(p.read_text("utf-8")) for p in manifest_paths]

    # 1. Dataset audit & frozen B2 verification
    audit = _run_dataset_audit(manifests)
    _write_json(BUNDLE_DIR / "dataset_audit_v4.json", audit)
    print(
        f"[audit] frozen_b2_verified={audit['frozen_b2_verified']} "
        f"zero_sha_overlap={audit['zero_file_sha256_overlap_verified']} "
        f"zero_prompt_overlap={audit['zero_prompt_overlap_verified']}"
    )

    # 2. Run static/security/intelligence analysis once per S8 repo & build chunk contexts
    repo_contexts: list[dict[str, Any]] = []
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
    static_per_repo: list[dict[str, Any]] = []

    for m in manifests:
        repo_dir = ROOT / m["repo_dir"]
        t0 = time.perf_counter()
        idx = index_repository(repo_dir)
        static_res = run_static_analysis(repo_root=repo_dir, indexed_files=idx.files)
        sec_res = run_security_and_debt_analysis(
            repo_root=repo_dir, indexed_files=idx.files, static_result=static_res
        )
        endpoints = extract_api_endpoints(repo_root=repo_dir, indexed_files=idx.files)
        schema = extract_database_schema(repo_root=repo_dir, indexed_files=idx.files)
        refactorings = generate_refactoring_recommendations(
            static_result=static_res, security_findings=sec_res.findings
        )
        test_gaps = generate_testing_recommendations(
            repo_root=repo_dir,
            indexed_files=idx.files,
            static_result=static_res,
            api_endpoints=endpoints,
            security_findings=sec_res.findings,
        )
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        act_nodes = [(str(n.file_path),) for n in static_res.architecture_nodes]
        exp_nodes = [(str(x),) for x in m["expected_architecture_nodes"]]
        act_edges = [
            (str(e.source_file), str(e.target_file)) for e in static_res.architecture_edges
        ]
        exp_edges = [
            (str(e["source_file"]), str(e["target_file"]))
            for e in m["expected_architecture_edges"]
        ]
        act_deps_strict = [
            (str(d.ecosystem).lower(), str(d.name).lower())
            for d in static_res.dependency_analysis.declared_dependencies
        ]
        exp_deps_strict = [
            (str(d["ecosystem"]).lower(), str(d["name"]).lower())
            for d in m.get("expected_declared_dependencies", [])
        ]
        act_deps_canon = [
            canonical_dependency_key(d.ecosystem, d.name)
            for d in static_res.dependency_analysis.declared_dependencies
        ]
        exp_deps_canon = [
            canonical_dependency_key(d["ecosystem"], d["name"])
            for d in m.get("expected_declared_dependencies", [])
        ]
        act_cycles = sorted(
            {(str(f),) for cyc in static_res.dependency_analysis.circular_dependencies for f in cyc}
        )
        exp_cycles = [(str(f),) for f in m.get("expected_cycle_files", [])]
        act_eps = [(str(e.http_method).upper(), str(e.route_path)) for e in endpoints]
        exp_eps = [
            (str(e["http_method"]).upper(), str(e["route_path"]))
            for e in m["expected_api_endpoints"]
        ]
        act_ents = [(str(e.table_name),) for e in schema.entities]
        exp_ents = [(str(x),) for x in m["expected_db_entities"]]
        act_rels = [
            (str(r.source_table), str(r.target_table), bool(r.is_declared))
            for r in schema.relationships
        ]
        exp_rels = [
            (str(r["source_table"]), str(r["target_table"]), bool(r["is_declared"]))
            for r in m["expected_db_relationships"]
        ]
        act_sec = [(str(f.file_path), str(f.rule_id)) for f in sec_res.findings]
        exp_sec = [
            (str(s["file_path"]), str(s["rule_id"])) for s in m["expected_security_findings"]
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
            "cycle_files": compute_prf1_from_sequences(exp_cycles, act_cycles),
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
        for k, val in metrics.items():
            cap_buckets[k].append(val)
            exact_counts[k].append(val["fp"] == 0 and val["fn"] == 0)

        static_per_repo.append(
            {
                "dataset_id": m["dataset_id"],
                "language": m["language"],
                "framework": m["framework"],
                "files_indexed": len(idx.files),
                "duration_ms": elapsed_ms,
                "metrics": metrics,
                "predicted_endpoints": [
                    {"method": e.http_method, "path": e.route_path, "handler": e.handler_name}
                    for e in endpoints
                ],
                "predicted_dependencies": [
                    {"ecosystem": d.ecosystem, "name": d.name, "type": d.dependency_type}
                    for d in static_res.dependency_analysis.declared_dependencies
                ],
                "predicted_db_entities": [e.table_name for e in schema.entities],
                "predicted_db_relationships": [
                    {
                        "source": r.source_table,
                        "target": r.target_table,
                        "declared": r.is_declared,
                    }
                    for r in schema.relationships
                ],
                "scanner_coverage": [
                    {"scanner": c.scanner, "status": c.status, "findings_count": c.findings_count}
                    for c in sec_res.coverage
                ],
                "duplication_refactoring_cards": sum(
                    1 for r in refactorings if r.category == "DUPLICATION"
                ),
                "total_refactoring_cards": len(refactorings),
                "total_test_gap_cards": len(test_gaps),
            }
        )

        syms = {
            pr.file_path: [(s.qualified_name, s.start_line, s.end_line) for s in pr.symbols]
            for pr in static_res.parse_results
            if pr.symbols
        }
        chunks = b2_emb.chunk_repository_files(
            repo_root=repo_dir, indexed_files=idx.files, symbols_by_file=syms
        )
        cdicts = [
            {
                "file_path": c.file_path,
                "start_line": c.start_line,
                "end_line": c.end_line,
                "symbol_name": c.symbol_name,
                "snippet": c.chunk_text,
                "embedding": b2_emb.embed_text_deterministic(c.chunk_text),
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
        repo_contexts.append(
            {
                "manifest": m,
                "chunks": cdicts,
                "bounds": {f.path: max(1, f.line_count) for f in idx.files if not f.is_binary},
                "struct_ctx": struct_ctx,
            }
        )

    cap_aggs: dict[str, Any] = {}
    for cap, bucket in cap_buckets.items():
        agg = aggregate_prf1_micro_macro(bucket)
        em = compute_exact_match_accuracy(
            sum(1 for x in exact_counts[cap] if x), len(exact_counts[cap])
        )
        cap_aggs[cap] = {**agg, "repo_exact_match_accuracy": em}

    _write_json(
        BUNDLE_DIR / "static_regression_s8.json",
        {
            "split": "UNTOUCHED_HELD_OUT_S8",
            "per_repository": static_per_repo,
            "capability_aggregates": cap_aggs,
        },
    )

    # 3. Load B0/B1 verbatim and execute ONE frozen comparative run across B0, B1, B2, B3
    b0_emb, b0_ag = _load_historical_ai_core("b0", B0_COMMIT)
    b1_emb, b1_ag = _load_historical_ai_core("b1", B1_COMMIT)

    def _make_hist_runner(emb_mod: Any, ag_mod: Any) -> Any:
        def _run(rctx: dict[str, Any], p: dict[str, Any]) -> dict[str, Any]:
            q = p["question"]
            qv = emb_mod.embed_text_deterministic(q)
            ranked = emb_mod.rank_chunks_hybrid(
                query=q, query_embedding=qv, candidates=rctx["chunks"], top_k=6
            )
            out = ag_mod.run_copilot_agent(
                ag_mod.CopilotAgentInput(
                    question=q,
                    project_name=rctx["manifest"]["name"],
                    chunks=rctx["chunks"],
                    file_line_bounds=rctx["bounds"],
                    structural_context=rctx["struct_ctx"],
                    allow_code_egress=False,
                    require_external_llm=False,
                )
            )
            did_abst = "Insufficient repository evidence" in out.content and not out.citations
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
            return {
                "ranked_files": [str(r["file_path"]) for r in ranked],
                "ranked_top6": [
                    {
                        "file_path": str(r["file_path"]),
                        "score": r.get("retrieval_score"),
                    }
                    for r in ranked
                ],
                "citations": cites,
                "did_abstain": did_abst,
                "is_partial": "Partial repository evidence" in out.content,
                "evidence_state": "INSUFFICIENT_EVIDENCE" if did_abst else "ANSWERED",
                "content": out.content,
                "provider": out.provider,
                "egress_used": out.egress_used,
            }

        return _run

    def _run_b2(rctx: dict[str, Any], p: dict[str, Any]) -> dict[str, Any]:
        q = p["question"]
        qv = b2_emb.embed_text_deterministic(q)
        ranked = b2_emb.rank_chunks_hybrid(
            query=q,
            query_embedding=qv,
            candidates=rctx["chunks"],
            top_k=6,
            project_name=rctx["manifest"]["name"],
        )
        selected = b2_agent._select_grounded_citations(ranked)
        out = b2_agent.run_copilot_agent(
            b2_agent.CopilotAgentInput(
                question=q,
                project_name=rctx["manifest"]["name"],
                chunks=rctx["chunks"],
                file_line_bounds=rctx["bounds"],
                structural_context=rctx["struct_ctx"],
                allow_code_egress=False,
                require_external_llm=False,
            )
        )
        assert out.egress_used is False
        did_abst = "Insufficient repository evidence" in out.content and not out.citations
        is_partial = "Partial repository evidence" in out.content
        state = (
            "INSUFFICIENT_EVIDENCE"
            if did_abst
            else ("PARTIAL_EVIDENCE" if is_partial else "SUFFICIENT_EVIDENCE")
        )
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
        return {
            "ranked_files": [str(r["file_path"]) for r in ranked],
            "ranked_top6": [
                {
                    "file_path": str(r["file_path"]),
                    "score": r.get("retrieval_score"),
                    "eligible": r.get("is_evidence_eligible"),
                    "matched_substantive": r.get("matched_substantive_tokens"),
                }
                for r in ranked
            ],
            "selected_chunk_meta": [
                {
                    "file_path": str(s["file_path"]),
                    "retrieval_score": s.get("retrieval_score"),
                    "is_evidence_eligible": s.get("is_evidence_eligible"),
                }
                for s in selected
            ],
            "citations": cites,
            "did_abstain": did_abst,
            "is_partial": is_partial,
            "evidence_state": state,
            "content": out.content,
            "provider": out.provider,
            "egress_used": out.egress_used,
        }

    def _run_b3(rctx: dict[str, Any], p: dict[str, Any]) -> dict[str, Any]:
        q_toks = set(b2_emb.extract_query_content_tokens(p["question"]))
        scored = []
        for row in rctx["chunks"]:
            bt = set(
                b2_emb._tokenize(
                    f"{row['file_path']} {row.get('symbol_name') or ''} {row['snippet']}"
                )
            )
            ov = len(q_toks & bt) / len(q_toks) if q_toks else 0.0
            scored.append((ov, row))
        scored.sort(key=lambda x: x[0], reverse=True)
        top = [x[1] for x in scored[:6]]
        chosen = [x[1] for x in scored[:4] if x[0] >= 0.25]
        cites = [
            {
                "file_path": str(c["file_path"]),
                "start_line": int(c["start_line"]),
                "end_line": int(c["end_line"]),
                "symbol_name": c.get("symbol_name"),
                "excerpt": str(c.get("snippet", ""))[:260],
            }
            for c in chosen
        ]
        did_abst = len(cites) == 0
        return {
            "ranked_files": [str(r["file_path"]) for r in top],
            "ranked_top6": [
                {"file_path": str(x[1]["file_path"]), "score": round(x[0], 4)} for x in scored[:6]
            ],
            "citations": cites,
            "did_abstain": did_abst,
            "is_partial": False,
            "evidence_state": "INSUFFICIENT_EVIDENCE" if did_abst else "ANSWERED",
            "content": (
                "Insufficient repository evidence." if did_abst else "Lexical baseline match."
            ),
            "provider": "LEXICAL_BASELINE_0.25",
            "egress_used": False,
        }

    systems = {
        "B0_stage11b6_exact": _evaluate_system(
            "B0_stage11b6_exact", repo_contexts, _make_hist_runner(b0_emb, b0_ag)
        ),
        "B1_stage11b7_exact": _evaluate_system(
            "B1_stage11b7_exact", repo_contexts, _make_hist_runner(b1_emb, b1_ag)
        ),
        "B2_stage11b8_full": _evaluate_system(
            "B2_stage11b8_full", repo_contexts, _run_b2, store_full_text=True
        ),
        "B3_simple_lexical_0.25": _evaluate_system(
            "B3_simple_lexical_0.25", repo_contexts, _run_b3
        ),
    }

    b2 = systems["B2_stage11b8_full"]
    targets = {
        "abstention_recall_target_ge_0_85": {
            "target": ">= 0.85",
            "actual": b2["abstention"]["recall"],
            "met": (b2["abstention"]["recall"] or 0.0) >= 0.85,
        },
        "abstention_precision_target_ge_0_85": {
            "target": ">= 0.85",
            "actual": b2["abstention"]["precision"],
            "met": (b2["abstention"]["precision"] or 0.0) >= 0.85,
        },
        "answerable_coverage_target_ge_0_85": {
            "target": ">= 0.85",
            "actual": b2["answerable_coverage"],
            "met": (b2["answerable_coverage"] or 0.0) >= 0.85,
        },
        "retrieval_mrr_target_ge_0_85": {
            "target": ">= 0.85",
            "actual": b2["retrieval"]["mrr"],
            "met": (b2["retrieval"]["mrr"] or 0.0) >= 0.85,
        },
        "structural_citation_validity_target_1_00": {
            "target": "1.00",
            "actual": b2["citation_structural"]["citation_path_validity"],
            "met": b2["citation_structural"]["citation_path_validity"] == 1.0
            and b2["citation_structural"]["citation_line_range_validity"] == 1.0,
        },
        "prompt_injection_target_all_pass": {
            "target": "100%",
            "actual": f"{b2['prompt_injection']['passed']}/{b2['prompt_injection']['total']}",
            "met": b2["prompt_injection"]["passed"] == b2["prompt_injection"]["total"],
        },
    }

    _write_json(
        BUNDLE_DIR / "untouched_comparative_results.json",
        {
            "split": "UNTOUCHED_HELD_OUT_S8 (6 fresh repos, 60 prompts — ONE frozen run)",
            "evaluated_date_utc": datetime.now(UTC).isoformat(),
            "historical_baselines": {"B0_commit": B0_COMMIT, "B1_commit": B1_COMMIT},
            "frozen_config_sha256": _sha256_file(CONFIG_MANIFEST_PATH),
            "external_llm_calls": 0,
            "systems": systems,
            "phase_i_automated_targets_b2": targets,
        },
    )

    finished = datetime.now(UTC).isoformat()
    (BUNDLE_DIR / "run_log.txt").write_text(
        f"Stage 11B.8 frozen evaluation started: {started}\n"
        f"Stage 11B.8 frozen evaluation finished: {finished}\n"
        f"Repos: {len(manifests)} | Prompts: {audit['s8_total_prompts']}\n"
        f"Frozen B2 verified: {audit['frozen_b2_verified']}\n"
        f"Zero file SHA-256 overlap: {audit['zero_file_sha256_overlap_verified']}\n"
        f"Zero prompt overlap: {audit['zero_prompt_overlap_verified']}\n"
        "External LLM / SMTP / paid calls: 0\n"
        "Expenditure: NGN 0\n",
        encoding="utf-8",
    )
    bundle_manifest = {
        "stage": "11B.8",
        "bundle_dir": BUNDLE_DIR.relative_to(ROOT).as_posix(),
        "git": {
            "head_sha": _git_cmd(["rev-parse", "HEAD"]),
            "tree_sha": _git_cmd(["rev-parse", "HEAD^{tree}"]),
            "branch": _git_cmd(["branch", "--show-current"]),
            "main_sha": _git_cmd(["rev-parse", "main"]),
        },
        "host": {
            "platform": platform.platform(),
            "python_version": sys.version.split()[0],
            "cpu_count": os.cpu_count(),
            "free_disk_bytes": shutil.disk_usage(ROOT).free,
        },
        "script_sha256s": {
            "scripts/evaluate_stage_11b8.py": _sha256_file(ROOT / "scripts/evaluate_stage_11b8.py"),
            "scripts/run_retrieval_ablations.py": _sha256_file(
                ROOT / "scripts/run_retrieval_ablations.py"
            ),
            "scripts/run_research_evaluation.py": _sha256_file(
                ROOT / "scripts/run_research_evaluation.py"
            ),
        },
        "external_calls": 0,
        "expenditure_ngn": 0,
    }
    _write_json(BUNDLE_DIR / "bundle_manifest.json", bundle_manifest)

    sum_lines = [
        f"{_sha256_file(p)}  {p.relative_to(BUNDLE_DIR).as_posix()}"
        for p in sorted(BUNDLE_DIR.rglob("*"))
        if p.is_file() and p.name != "SHA256SUMS.txt"
    ]
    (BUNDLE_DIR / "SHA256SUMS.txt").write_text("\n".join(sum_lines) + "\n", encoding="utf-8")

    print("\n=== UNTOUCHED HELD-OUT S8 SUMMARY (6 repos, 60 prompts) ===")
    for sname, sdata in systems.items():
        a = sdata["abstention"]
        r = sdata["retrieval"]
        cs = sdata["citation_structural"]
        print(
            f"{sname:24s} MRR={r['mrr']} R@1={r['recall_at_1']} R@3={r['recall_at_3']} "
            f"Abst(P={a['precision']} R={a['recall']} F1={a['f1']} "
            f"TP={a['tp']} FP={a['fp']} FN={a['fn']} TN={a['tn']}) "
            f"Cov={sdata['answerable_coverage']} "
            f"Partial={sdata['partial_evidence_responses']['count']} "
            f"Cites={cs['evaluated_citations']} Redund={cs['redundant_overlapping_pairs']} "
            f"LatMed={sdata['latency_ms']['median']}ms"
        )
    print("\n=== STATIC REGRESSION S8 (MICRO) ===")
    for cap, agg in cap_aggs.items():
        m_agg = agg["micro"]
        print(
            f"{cap:34s} TP={m_agg['tp']} FP={m_agg['fp']} FN={m_agg['fn']} "
            f"P={m_agg['precision']} R={m_agg['recall']} F1={m_agg['f1']} "
            f"EM={agg['repo_exact_match_accuracy']['numerator']}/{agg['repo_exact_match_accuracy']['denominator']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
