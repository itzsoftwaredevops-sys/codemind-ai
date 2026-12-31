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
import shutil
import sys
import tempfile
import time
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
