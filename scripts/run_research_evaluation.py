"""Reproducible research evaluation runner for Stage 11B.5 / 11B.6 preparation.

Implements exact Precision, Recall, F1, Citation Precision, and Unsupported Claim Rate
with explicit undefined-denominator handling (`None` + `undefined_denominator=True`).

Supports:
  - Existing labeled benchmark manifests (`tests/benchmarks/manifests/*.json`)
  - Deterministic synthetic multi-tier repositories (`small`, `medium`, `large`)
    generated strictly in a temporary directory and removed automatically on exit.

Usage:
    .\\.venv\\Scripts\\python.exe scripts/run_research_evaluation.py --tier small
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import sys
import tempfile
import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for pkg_src in (
    ROOT / "packages" / "language-adapters" / "src",
    ROOT / "packages" / "analysis-core" / "src",
    ROOT / "packages" / "ai-core" / "src",
):
    if str(pkg_src) not in sys.path:
        sys.path.insert(0, str(pkg_src))

from analysis_core.ingestion.indexer import index_repository  # noqa: E402
from analysis_core.intelligence.api_extractor import extract_api_endpoints  # noqa: E402
from analysis_core.intelligence.db_extractor import extract_database_schema  # noqa: E402
from analysis_core.static_analysis.pipeline import run_static_analysis  # noqa: E402


def compute_prf1_strict(
    expected: set[tuple[Any, ...]],
    actual: set[tuple[Any, ...]],
) -> dict[str, Any]:
    """Compute TP, FP, FN, Precision, Recall, F1 with explicit undefined-denominator flags."""
    tp = len(expected & actual)
    fp = len(actual - expected)
    fn = len(expected - actual)
    prec_denom = tp + fp
    rec_denom = tp + fn

    precision: float | None = round(tp / prec_denom, 4) if prec_denom > 0 else None
    recall: float | None = round(tp / rec_denom, 4) if rec_denom > 0 else None
    if precision is not None and recall is not None and (precision + recall) > 0:
        f1: float | None = round(2.0 * precision * recall / (precision + recall), 4)
    else:
        f1 = None

    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "precision_undefined": prec_denom == 0,
        "recall_undefined": rec_denom == 0,
        "f1_undefined": f1 is None,
    }


def compute_citation_precision(correct_citations: int, evaluated_citations: int) -> dict[str, Any]:
    """Compute Citation Precision with explicit undefined-denominator reporting."""
    if evaluated_citations <= 0:
        return {"value": None, "numerator": 0, "denominator": 0, "undefined_denominator": True}
    return {
        "value": round(correct_citations / evaluated_citations, 4),
        "numerator": correct_citations,
        "denominator": evaluated_citations,
        "undefined_denominator": False,
    }


def compute_unsupported_claim_rate(unsupported_claims: int, total_claims: int) -> dict[str, Any]:
    """Compute Unsupported Claim Rate with explicit undefined-denominator reporting."""
    if total_claims <= 0:
        return {"value": None, "numerator": 0, "denominator": 0, "undefined_denominator": True}
    return {
        "value": round(unsupported_claims / total_claims, 4),
        "numerator": unsupported_claims,
        "denominator": total_claims,
        "undefined_denominator": False,
    }


SEMANTIC_SUPPORT_CLASSES: tuple[str, ...] = (
    "FULLY SUPPORTED",
    "PARTIALLY SUPPORTED",
    "UNSUPPORTED",
    "CONTRADICTED",
    "INSUFFICIENT EVIDENCE",
    "NOT APPLICABLE",
)


def compute_prf1_from_sequences(
    expected: Sequence[tuple[Any, ...]],
    actual: Sequence[tuple[Any, ...]],
) -> dict[str, Any]:
    """Compute set-deduplicated TP/FP/FN/P/R/F1 and explicitly report duplicate predictions."""
    exp_set = set(expected)
    act_set = set(actual)
    result = compute_prf1_strict(exp_set, act_set)
    result["raw_expected_count"] = len(expected)
    result["unique_expected_count"] = len(exp_set)
    result["raw_prediction_count"] = len(actual)
    result["unique_prediction_count"] = len(act_set)
    result["duplicate_predictions"] = len(actual) - len(act_set)
    return result


def compute_exact_match_accuracy(exact_matches: int, total: int) -> dict[str, Any]:
    """Compute exact-match accuracy with explicit undefined-denominator handling."""
    if total <= 0:
        return {"value": None, "numerator": 0, "denominator": 0, "undefined_denominator": True}
    return {
        "value": round(exact_matches / total, 4),
        "numerator": exact_matches,
        "denominator": total,
        "undefined_denominator": False,
    }


def compute_retrieval_recall_at_k(
    relevant_items: Sequence[str],
    ranked_items: Sequence[str],
    k: int,
) -> dict[str, Any]:
    """Compute Recall@K over deduplicated ranked items preserving first occurrence order."""
    relevant_set = set(relevant_items)
    if not relevant_set:
        return {
            "k": k,
            "value": None,
            "hits": 0,
            "relevant_total": 0,
            "undefined_denominator": True,
        }
    dedup_ranked: list[str] = []
    seen: set[str] = set()
    for item in ranked_items:
        if item not in seen:
            seen.add(item)
            dedup_ranked.append(item)
    top_k = set(dedup_ranked[: max(0, k)])
    hits = len(relevant_set & top_k)
    return {
        "k": k,
        "value": round(hits / len(relevant_set), 4),
        "hits": hits,
        "relevant_total": len(relevant_set),
        "undefined_denominator": False,
    }


def compute_mrr(
    queries: Sequence[tuple[Sequence[str], Sequence[str]]],
) -> dict[str, Any]:
    """Compute Mean Reciprocal Rank across (relevant_items, ranked_items) query pairs."""
    reciprocal_ranks: list[float] = []
    excluded_empty = 0
    for relevant_items, ranked_items in queries:
        rel_set = set(relevant_items)
        if not rel_set:
            excluded_empty += 1
            continue
        seen: set[str] = set()
        rr = 0.0
        rank = 0
        for item in ranked_items:
            if item in seen:
                continue
            seen.add(item)
            rank += 1
            if item in rel_set:
                rr = 1.0 / rank
                break
        reciprocal_ranks.append(rr)
    if not reciprocal_ranks:
        return {
            "value": None,
            "evaluated_queries": 0,
            "excluded_empty_relevant": excluded_empty,
            "undefined_denominator": True,
        }
    return {
        "value": round(sum(reciprocal_ranks) / len(reciprocal_ranks), 4),
        "evaluated_queries": len(reciprocal_ranks),
        "excluded_empty_relevant": excluded_empty,
        "undefined_denominator": False,
    }


def compute_citation_structural_metrics(
    citations: Sequence[Mapping[str, Any]],
    file_line_bounds: Mapping[str, int],
) -> dict[str, Any]:
    """Evaluate citation path validity and line-range validity separately from semantics."""
    total = len(citations)
    if total <= 0:
        return {
            "evaluated_citations": 0,
            "path_valid_count": 0,
            "line_range_valid_count": 0,
            "citation_path_validity": None,
            "citation_line_range_validity": None,
            "undefined_denominator": True,
        }
    path_valid = 0
    range_valid = 0
    for cite in citations:
        fpath = str(cite.get("file_path") or "").strip().lstrip("/")
        if fpath not in file_line_bounds:
            continue
        path_valid += 1
        max_lines = int(file_line_bounds[fpath])
        try:
            s_line = int(cite["start_line"])
            e_line = int(cite["end_line"])
        except (KeyError, TypeError, ValueError):
            continue
        if 1 <= s_line <= e_line <= max_lines:
            range_valid += 1
    return {
        "evaluated_citations": total,
        "path_valid_count": path_valid,
        "line_range_valid_count": range_valid,
        "citation_path_validity": round(path_valid / total, 4),
        "citation_line_range_validity": round(range_valid / total, 4),
        "undefined_denominator": False,
    }


def compute_abstention_metrics(
    cases: Sequence[tuple[bool, bool]],
) -> dict[str, Any]:
    """Compute Abstention P/R/F1 from (should_abstain, did_abstain) pairs."""
    tp = sum(1 for exp, act in cases if exp and act)
    fp = sum(1 for exp, act in cases if not exp and act)
    fn = sum(1 for exp, act in cases if exp and not act)
    tn = sum(1 for exp, act in cases if not exp and not act)
    p_denom = tp + fp
    r_denom = tp + fn
    precision = round(tp / p_denom, 4) if p_denom > 0 else None
    recall = round(tp / r_denom, 4) if r_denom > 0 else None
    f1 = (
        round(2.0 * precision * recall / (precision + recall), 4)
        if precision is not None and recall is not None and (precision + recall) > 0
        else None
    )
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "precision_undefined": p_denom == 0,
        "recall_undefined": r_denom == 0,
        "f1_undefined": f1 is None,
    }


def summarize_semantic_support_classes(labels: Sequence[str]) -> dict[str, Any]:
    """Count claim evaluations across the 6 canonical rubric support classes."""
    counts = dict.fromkeys(SEMANTIC_SUPPORT_CLASSES, 0)
    unknown: list[str] = []
    for label in labels:
        if label in counts:
            counts[label] += 1
        else:
            unknown.append(label)
    return {"counts": counts, "total": len(labels), "unknown_labels": unknown}


def aggregate_prf1_micro_macro(
    per_case: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Aggregate per-case TP/FP/FN dicts into both micro and macro P/R/F1 summaries."""
    tp = sum(int(m["tp"]) for m in per_case)
    fp = sum(int(m["fp"]) for m in per_case)
    fn = sum(int(m["fn"]) for m in per_case)
    p_denom = tp + fp
    r_denom = tp + fn
    micro_p = round(tp / p_denom, 4) if p_denom > 0 else None
    micro_r = round(tp / r_denom, 4) if r_denom > 0 else None
    micro_f1 = (
        round(2.0 * micro_p * micro_r / (micro_p + micro_r), 4)
        if micro_p is not None and micro_r is not None and (micro_p + micro_r) > 0
        else None
    )

    p_vals = [float(m["precision"]) for m in per_case if m.get("precision") is not None]
    r_vals = [float(m["recall"]) for m in per_case if m.get("recall") is not None]
    f_vals = [float(m["f1"]) for m in per_case if m.get("f1") is not None]
    return {
        "micro": {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": micro_p,
            "recall": micro_r,
            "f1": micro_f1,
            "precision_undefined": p_denom == 0,
            "recall_undefined": r_denom == 0,
            "f1_undefined": micro_f1 is None,
        },
        "macro": {
            "precision": round(sum(p_vals) / len(p_vals), 4) if p_vals else None,
            "precision_defined_n": len(p_vals),
            "recall": round(sum(r_vals) / len(r_vals), 4) if r_vals else None,
            "recall_defined_n": len(r_vals),
            "f1": round(sum(f_vals) / len(f_vals), 4) if f_vals else None,
            "f1_defined_n": len(f_vals),
            "total_cases": len(per_case),
        },
    }


def wilson_ci_95(successes: int, n: int, *, min_n: int = 10) -> dict[str, Any]:
    """Compute 95% Wilson score interval only when n >= min_n under Bernoulli independence."""
    if n < min_n or n <= 0:
        return {
            "low": None,
            "high": None,
            "n": n,
            "computed": False,
            "reason": f"sample_size_below_threshold (n={n} < {min_n})",
            "assumption": "independent Bernoulli trials",
        }
    z = 1.959963984540054
    p_hat = successes / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p_hat + z2 / (2.0 * n)) / denom
    half = (z * math.sqrt((p_hat * (1.0 - p_hat) + z2 / (4.0 * n)) / n)) / denom
    return {
        "low": round(max(0.0, center - half), 4),
        "high": round(min(1.0, center + half), 4),
        "n": n,
        "computed": True,
        "reason": "computed",
        "assumption": "independent Bernoulli trials; Wilson score 95% CI",
    }


def _generate_synthetic_fixture(base_dir: Path, tier: str) -> dict[str, Any]:
    """Generate a deterministic multi-language fixture with independent ground truth."""
    counts = {"small": 8, "medium": 45, "large": 200}
    n_modules = counts[tier]
    expected_deps: set[tuple[str, str]] = set()
    expected_routes: set[tuple[str, str]] = set()

    (base_dir / "src" / "services").mkdir(parents=True, exist_ok=True)
    (base_dir / "src" / "routes").mkdir(parents=True, exist_ok=True)
    (base_dir / "src" / "core.py").write_text(
        "def compute(x: int) -> int:\n    return x * 2\n", encoding="utf-8"
    )
    for i in range(n_modules):
        svc_rel = f"src/services/svc_{i}.py"
        (base_dir / svc_rel).write_text(
            f"from src.core import compute\n"
            f"def run_{i}(v: int) -> int:\n"
            f"    return compute(v) + {i}\n",
            encoding="utf-8",
        )
        expected_deps.add((svc_rel, "src/core.py"))

    router_lines = ["from fastapi import FastAPI", "app = FastAPI()"]
    for i in range(min(n_modules, 10)):
        route_path = f"/items/{i}"
        router_lines.append(f"@app.get('{route_path}')")
        router_lines.append(f"def get_item_{i}() -> dict[str, int]:")
        router_lines.append(f"    return {{'id': {i}}}")
        expected_routes.add(("GET", route_path))
    (base_dir / "src" / "routes" / "api.py").write_text(
        "\n".join(router_lines) + "\n", encoding="utf-8"
    )

    return {
        "tier": tier,
        "modules_generated": n_modules,
        "expected_internal_edges": expected_deps,
        "expected_routes": expected_routes,
    }


def evaluate_existing_manifests() -> list[dict[str, Any]]:
    """Evaluate the 3 existing labeled benchmark manifests under tests/benchmarks/manifests."""
    results: list[dict[str, Any]] = []
    manifests_dir = ROOT / "tests" / "benchmarks" / "manifests"
    for mp in sorted(manifests_dir.glob("*.json")):
        manifest = json.loads(mp.read_text(encoding="utf-8"))
        repo_dir = ROOT / manifest["repo_dir"]
        t0 = time.perf_counter()
        idx = index_repository(repo_dir)
        static_res = run_static_analysis(repo_root=repo_dir, indexed_files=idx.files)
        endpoints = extract_api_endpoints(repo_root=repo_dir, indexed_files=idx.files)
        schema = extract_database_schema(repo_root=repo_dir, indexed_files=idx.files)
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

        exp_edges = {
            (str(e["source_file"]), str(e["target_file"]))
            for e in manifest.get("expected_architecture_edges", [])
        }
        act_edges = {
            (str(e.source_file), str(e.target_file)) for e in static_res.architecture_edges
        }
        exp_eps = {
            (str(ep["http_method"]).upper(), str(ep["route_path"]))
            for ep in manifest.get("expected_api_endpoints", [])
        }
        act_eps = {(str(ep.http_method).upper(), str(ep.route_path)) for ep in endpoints}
        exp_rels = {
            (str(r["source_table"]), str(r["target_table"]), bool(r["is_declared"]))
            for r in manifest.get("expected_db_relationships", [])
        }
        act_rels = {
            (str(r.source_table), str(r.target_table), bool(r.is_declared))
            for r in schema.relationships
        }
        results.append(
            {
                "manifest": mp.name,
                "files_indexed": len(idx.files),
                "duration_ms": elapsed_ms,
                "dependency_edges": compute_prf1_strict(exp_edges, act_edges),
                "api_endpoints": compute_prf1_strict(exp_eps, act_eps),
                "db_relationships": compute_prf1_strict(exp_rels, act_rels),
            }
        )
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 11B.5/11B.6 research evaluation runner.")
    parser.add_argument("--tier", choices=("small", "medium", "large"), default="small")
    args = parser.parse_args()

    existing = evaluate_existing_manifests()
    tmp_dir = Path(tempfile.mkdtemp(prefix=f"codemind_eval_{args.tier}_"))
    try:
        gt = _generate_synthetic_fixture(tmp_dir, args.tier)
        t0 = time.perf_counter()
        idx = index_repository(tmp_dir)
        static_res = run_static_analysis(repo_root=tmp_dir, indexed_files=idx.files)
        endpoints = extract_api_endpoints(repo_root=tmp_dir, indexed_files=idx.files)
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

        act_edges = {
            (str(e.source_file), str(e.target_file)) for e in static_res.architecture_edges
        }
        act_routes = {(str(ep.http_method).upper(), str(ep.route_path)) for ep in endpoints}
        synthetic = {
            "tier": args.tier,
            "files_indexed": len(idx.files),
            "duration_ms": elapsed_ms,
            "dependency_edges": compute_prf1_strict(gt["expected_internal_edges"], act_edges),
            "api_endpoints": compute_prf1_strict(gt["expected_routes"], act_routes),
        }
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    print(
        json.dumps(
            {
                "existing_labeled_benchmarks": existing,
                "synthetic_tier_benchmark": synthetic,
                "temp_cleaned": not tmp_dir.exists(),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
