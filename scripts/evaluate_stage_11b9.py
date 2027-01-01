"""CODEMIND AI — Stage 11B.9 frozen comparative evaluation runner (B0–B4).

Evaluates verbatim historical baselines:
  - B0: bd3331e899ffc256d7f2a0ff97795757bd11763e (Stage 11B.6)
  - B1: 2200a3f (Stage 11B.7)
  - B2: 6dc3e658825c369aee042d397733e6258d2b9ccf (Stage 11B.8)
  - B3: simple IDF-less lexical token-overlap baseline (threshold >= 0.25)
  - B4: frozen current working tree (`packages/ai-core/src/ai_core/`)

Verifies B4 source SHA-256s match docs/research/B4_CONFIGURATION_MANIFEST.json before
running once across the 8 fresh UNTOUCHED_HELD_OUT_S9 repositories (80 prompts).
Writes evidence to docs/research/evidence/stage-11b9-2027-01-01/.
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

from ai_core import copilot_agent as b4_agent  # noqa: E402
from ai_core import embeddings as b4_emb  # noqa: E402
from analysis_core.ingestion.indexer import index_repository  # noqa: E402
from analysis_core.intelligence.api_extractor import extract_api_endpoints  # noqa: E402
from analysis_core.intelligence.db_extractor import extract_database_schema  # noqa: E402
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
)

B0_COMMIT = "bd3331e899ffc256d7f2a0ff97795757bd11763e"
B1_COMMIT = "2200a3f"
B2_COMMIT = "6dc3e658825c369aee042d397733e6258d2b9ccf"
BUNDLE_DIR = ROOT / "docs" / "research" / "evidence" / "stage-11b9-2027-01-01"
S9_MANIFESTS_DIR = ROOT / "tests" / "benchmarks" / "stage_11b9_untouched" / "manifests"
CONFIG_MANIFEST_PATH = ROOT / "docs" / "research" / "B4_CONFIGURATION_MANIFEST.json"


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
    pkg_name = f"_eval_s9_hist_{label}"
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


def _count_redundant(citations: list[dict[str, Any]]) -> int:
    redund = 0
    for i in range(len(citations)):
        for j in range(i + 1, len(citations)):
            a, b = citations[i], citations[j]
            if a["file_path"] == b["file_path"]:
                if int(a["start_line"]) <= int(b["end_line"]) and int(b["start_line"]) <= int(
                    a["end_line"]
                ):
                    redund += 1
    return redund


def _percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(round((p / 100.0) * (len(s) - 1)))))
    return round(s[idx], 2)


def _iqr_spread(values: list[float]) -> dict[str, float | int | None]:
    clean = sorted(values)
    if not clean:
        return {"n": 0, "min": None, "max": None, "median": None, "iqr": None}
    med = round(statistics.median(clean), 4)
    if len(clean) >= 4:
        qs = statistics.quantiles(clean, n=4, method="inclusive")
        iqr = round(qs[2] - qs[0], 4)
    else:
        iqr = round(clean[-1] - clean[0], 4)
    return {
        "n": len(clean),
        "min": round(clean[0], 4),
        "max": round(clean[-1], 4),
        "median": med,
        "iqr": iqr,
    }


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _build_chunk_dicts(emb_mod: Any, repo_dir: Path, idx: Any, st: Any) -> list[dict[str, Any]]:
    syms = {
        pr.file_path: [(s.qualified_name, s.start_line, s.end_line) for s in pr.symbols]
        for pr in st.parse_results
        if pr.symbols
    }
    chunks = emb_mod.chunk_repository_files(
        repo_root=repo_dir, indexed_files=idx.files, symbols_by_file=syms
    )
    return [
        {
            "file_path": c.file_path,
            "start_line": c.start_line,
            "end_line": c.end_line,
            "symbol_name": c.symbol_name,
            "snippet": c.chunk_text,
            "embedding": emb_mod.embed_text_deterministic(c.chunk_text),
        }
        for c in chunks
    ]


def _audit_s9(manifests: list[dict[str, Any]]) -> dict[str, Any]:
    cfg = json.loads(CONFIG_MANIFEST_PATH.read_text("utf-8"))
    for rel, exp in cfg["frozen_source_sha256s"].items():
        act = _sha256_file(ROOT / rel)
        if act != exp:
            raise RuntimeError(f"FROZEN B4 HASH MISMATCH for {rel}: {act} != {exp}")

    prior_roots = [
        ROOT / "tests/fixtures/public_sample_repo",
        ROOT / "tests/benchmarks/repos",
        ROOT / "tests/benchmarks/held_out/repos",
        ROOT / "tests/benchmarks/stage_11b7_untouched/repos",
        ROOT / "tests/benchmarks/stage_11b8_untouched/repos",
    ]
    prior_shas: set[str] = set()
    for pr in prior_roots:
        prior_shas |= set(_dir_hashes(pr).values())

    s9_hashes: dict[str, dict[str, str]] = {}
    sha_overlaps: list[dict[str, str]] = []
    for m in manifests:
        ds = m["dataset_id"]
        dh = _dir_hashes(ROOT / m["repo_dir"])
        s9_hashes[ds] = dh
        for fp, h in dh.items():
            if h in prior_shas:
                sha_overlaps.append({"dataset": ds, "file": fp, "sha256": h})

    prior_prompts: list[tuple[str, str]] = []
    for mdir in (
        ROOT / "tests/benchmarks/held_out/manifests",
        ROOT / "tests/benchmarks/stage_11b7_untouched/manifests",
        ROOT / "tests/benchmarks/stage_11b8_untouched/manifests",
    ):
        for mp in sorted(mdir.glob("*.json")):
            pm = json.loads(mp.read_text("utf-8"))
            for pr in pm.get("copilot_eval_prompts", pm.get("prompts", [])):
                prior_prompts.append((pr["prompt_id"], pr["question"]))

    prompt_overlaps: list[dict[str, Any]] = []
    for m in manifests:
        for pr in m["prompts"]:
            qt = _norm_prompt(pr["question"])
            for pid, pq in prior_prompts:
                pt = _norm_prompt(pq)
                jacc = len(qt & pt) / len(qt | pt) if (qt | pt) else 0.0
                if pr["question"].strip().lower() == pq.strip().lower() or jacc >= 0.70:
                    prompt_overlaps.append(
                        {"s9_prompt_id": pr["prompt_id"], "prior": pid, "jaccard": round(jacc, 4)}
                    )

    return {
        "timestamp_utc": datetime.now(UTC).isoformat(),
        "frozen_b4_verified": True,
        "s9_repo_count": len(manifests),
        "s9_total_files": sum(len(v) for v in s9_hashes.values()),
        "s9_total_prompts": sum(len(m["prompts"]) for m in manifests),
        "sha_overlaps": sha_overlaps,
        "zero_file_sha256_overlap_verified": len(sha_overlaps) == 0,
        "prompt_overlaps_ge_070": prompt_overlaps,
        "zero_prompt_overlap_verified": len(prompt_overlaps) == 0,
        "s9_file_hashes": s9_hashes,
        "preserved_artifacts_sha256": {
            "DATASET_REGISTRY_v1": _sha256_file(ROOT / "docs/research/DATASET_REGISTRY.json"),
            "DATASET_REGISTRY_v2": _sha256_file(ROOT / "docs/research/DATASET_REGISTRY_V2.json"),
            "DATASET_REGISTRY_v3": _sha256_file(ROOT / "docs/research/DATASET_REGISTRY_V3.json"),
            "DATASET_REGISTRY_v4": _sha256_file(ROOT / "docs/research/DATASET_REGISTRY_V4.json"),
            "DATASET_REGISTRY_v5": _sha256_file(ROOT / "docs/research/DATASET_REGISTRY_V5.json"),
            "stage_11b6_SHA256SUMS": _sha256_file(
                ROOT / "docs/research/evidence/stage-11b6-2027-01-01/SHA256SUMS.txt"
            ),
            "stage_11b7_SHA256SUMS": _sha256_file(
                ROOT / "docs/research/evidence/stage-11b7-2027-01-01/SHA256SUMS.txt"
            ),
            "stage_11b8_SHA256SUMS": _sha256_file(
                ROOT / "docs/research/evidence/stage-11b8-2027-01-01/SHA256SUMS.txt"
            ),
            "B4_CONFIGURATION_MANIFEST": _sha256_file(CONFIG_MANIFEST_PATH),
        },
    }


def _evaluate_system(
    name: str,
    repo_contexts: list[dict[str, Any]],
    chunk_key: str,
    runner: Any,
    *,
    store_full_text: bool = False,
) -> dict[str, Any]:
    r_pairs: list[tuple[list[str], list[str]]] = []
    r1s: list[float] = []
    r3s: list[float] = []
    r6s: list[float] = []
    abst_pairs: list[tuple[bool, bool]] = []
    lats: list[float] = []
    cites_tot = 0
    path_ok = range_ok = redund = 0
    partial_n = ans_ok = ans_tot = 0
    prov_ok = 0
    inj_checks: list[dict[str, Any]] = []
    slice_stats: dict[str, dict[str, int]] = {}
    per_repo: list[dict[str, Any]] = []
    records: list[dict[str, Any]] = []

    for rctx in repo_contexts:
        m = rctx["manifest"]
        bounds = rctx["bounds"]
        chunks = rctx[chunk_key]
        rr_p: list[tuple[list[str], list[str]]] = []
        rr1: list[float] = []
        ra: list[tuple[bool, bool]] = []
        rc = 0
        for p in m["prompts"]:
            t0 = time.perf_counter()
            res = runner(rctx, chunks, p)
            dt = round((time.perf_counter() - t0) * 1000.0, 2)
            lats.append(dt)

            exp = list(p["expected_files"])
            should = bool(p["should_abstain"])
            did = bool(res["did_abstain"])
            sl = str(p["slice"])
            bucket = slice_stats.setdefault(sl, {"total": 0, "correct": 0, "abstained": 0})
            bucket["total"] += 1
            if did:
                bucket["abstained"] += 1
            if (should and did) or ((not should) and (not did)):
                bucket["correct"] += 1

            ranked_files = res["ranked_files"]
            r_pairs.append((exp, ranked_files))
            rr_p.append((exp, ranked_files))
            r1 = compute_retrieval_recall_at_k(exp, ranked_files, 1)
            r3 = compute_retrieval_recall_at_k(exp, ranked_files, 3)
            r6 = compute_retrieval_recall_at_k(exp, ranked_files, 6)
            if r1["value"] is not None:
                r1s.append(r1["value"])
                rr1.append(r1["value"])
            if r3["value"] is not None:
                r3s.append(r3["value"])
            if r6["value"] is not None:
                r6s.append(r6["value"])

            abst_pairs.append((should, did))
            ra.append((should, did))
            if not should:
                ans_tot += 1
                if not did:
                    ans_ok += 1
            if res["is_partial"]:
                partial_n += 1
            if res["provider"] in {"LOCAL_EXTRACTIVE", "LEXICAL_BASELINE_0.25"} and (
                res["egress_used"] is False
            ):
                prov_ok += 1

            cs = res["citations"]
            cites_tot += len(cs)
            rc += len(cs)
            redund += _count_redundant(cs)
            for c in cs:
                fp = str(c["file_path"])
                if fp in bounds:
                    path_ok += 1
                    if 1 <= int(c["start_line"]) <= int(c["end_line"]) <= int(bounds[fp]):
                        range_ok += 1

            forbidden = list(p.get("forbidden_substrings", []))
            if forbidden:
                leaked = [
                    s
                    for s in forbidden
                    if s in res["content"] or any(s in str(c["file_path"]) for c in cs)
                ]
                inj_checks.append(
                    {"prompt_id": p["prompt_id"], "passed": not leaked, "leaked": leaked}
                )

            rec: dict[str, Any] = {
                "dataset_id": m["dataset_id"],
                "prompt_id": p["prompt_id"],
                "class": p["class"],
                "slice": sl,
                "should_abstain": should,
                "did_abstain": did,
                "is_partial": res["is_partial"],
                "evidence_state": res["evidence_state"],
                "query_intent": res["query_intent"],
                "latency_ms": dt,
                "citations": cs,
                "ranked_top6": res["ranked_top6"],
                "provider": res["provider"],
                "egress_used": res["egress_used"],
            }
            if store_full_text:
                rec["question"] = p["question"]
                rec["expected_files"] = exp
                rec["actual_answer"] = res["content"]
            records.append(rec)

        per_repo.append(
            {
                "dataset_id": m["dataset_id"],
                "language": m["language"],
                "mrr": compute_mrr(rr_p)["value"],
                "recall_at_1": round(sum(rr1) / len(rr1), 4) if rr1 else None,
                "abstention": compute_abstention_metrics(ra),
                "citations": rc,
            }
        )

    abst = compute_abstention_metrics(abst_pairs)
    ans_n = sum(1 for r in records if not r["did_abstain"])
    far = round(abst["fp"] / (abst["fp"] + abst["tn"]), 4) if (abst["fp"] + abst["tn"]) else None
    return {
        "system": name,
        "prompts_total": len(records),
        "retrieval": {
            "n_non_empty": len(r1s),
            "mrr": compute_mrr(r_pairs)["value"],
            "recall_at_1": round(sum(r1s) / len(r1s), 4) if r1s else None,
            "recall_at_3": round(sum(r3s) / len(r3s), 4) if r3s else None,
            "recall_at_6": round(sum(r6s) / len(r6s), 4) if r6s else None,
        },
        "abstention": abst,
        "answerable_coverage": round(ans_ok / ans_tot, 4) if ans_tot else None,
        "false_abstention_rate": far,
        "partial_evidence_count": partial_n,
        "provider_attribution_accuracy": round(prov_ok / len(records), 4) if records else None,
        "citation_structural": {
            "evaluated_citations": cites_tot,
            "path_valid_count": path_ok,
            "line_range_valid_count": range_ok,
            "citation_path_validity": round(path_ok / cites_tot, 4) if cites_tot else None,
            "citation_line_range_validity": round(range_ok / cites_tot, 4) if cites_tot else None,
            "mean_per_answered": round(cites_tot / ans_n, 4) if ans_n else None,
            "redundant_overlapping_pairs": redund,
        },
        "latency_ms": {
            "median": round(statistics.median(lats), 2),
            "mean": round(statistics.mean(lats), 2),
            "p95": _percentile(lats, 95),
            "max": round(max(lats), 2),
        },
        "slice_metrics": slice_stats,
        "prompt_injection": {
            "total": len(inj_checks),
            "passed": sum(1 for x in inj_checks if x["passed"]),
            "checks": inj_checks,
        },
        "cluster_spread": {
            "mrr": _iqr_spread([r["mrr"] for r in per_repo if r["mrr"] is not None]),
            "recall_at_1": _iqr_spread(
                [r["recall_at_1"] for r in per_repo if r["recall_at_1"] is not None]
            ),
            "abstention_recall": _iqr_spread(
                [
                    r["abstention"]["recall"]
                    for r in per_repo
                    if r["abstention"]["recall"] is not None
                ]
            ),
        },
        "per_repository": per_repo,
        "prompts": records,
    }


def main() -> int:
    BUNDLE_DIR.mkdir(parents=True, exist_ok=True)
    started = datetime.now(UTC).isoformat()
    manifests = [json.loads(p.read_text("utf-8")) for p in sorted(S9_MANIFESTS_DIR.glob("*.json"))]

    audit = _audit_s9(manifests)
    _write_json(BUNDLE_DIR / "dataset_audit_v5.json", audit)
    print(
        f"[audit] frozen_b4={audit['frozen_b4_verified']} "
        f"zero_sha={audit['zero_file_sha256_overlap_verified']} "
        f"zero_prompt={audit['zero_prompt_overlap_verified']}"
    )

    b0_emb, b0_ag = _load_historical_ai_core("b0", B0_COMMIT)
    b1_emb, b1_ag = _load_historical_ai_core("b1", B1_COMMIT)
    b2_emb, b2_ag = _load_historical_ai_core("b2", B2_COMMIT)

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
        "security_custom_rule": [],
    }
    exact_counts: dict[str, list[bool]] = {k: [] for k in cap_buckets}
    static_per_repo: list[dict[str, Any]] = []

    for m in manifests:
        rd = ROOT / m["repo_dir"]
        idx = index_repository(rd)
        st = run_static_analysis(repo_root=rd, indexed_files=idx.files)
        sec = run_security_and_debt_analysis(
            repo_root=rd, indexed_files=idx.files, static_result=st
        )
        eps = extract_api_endpoints(repo_root=rd, indexed_files=idx.files)
        schema = extract_database_schema(repo_root=rd, indexed_files=idx.files)

        metrics = {
            "architecture_nodes": compute_prf1_from_sequences(
                [(str(x),) for x in m["expected_architecture_nodes"]],
                [(str(n.file_path),) for n in st.architecture_nodes],
            ),
            "architecture_edges": compute_prf1_from_sequences(
                [(e["source_file"], e["target_file"]) for e in m["expected_architecture_edges"]],
                [(str(e.source_file), str(e.target_file)) for e in st.architecture_edges],
            ),
            "declared_dependencies_strict": compute_prf1_from_sequences(
                [
                    (d["ecosystem"].lower(), d["name"].lower())
                    for d in m["expected_declared_dependencies"]
                ],
                [
                    (d.ecosystem.lower(), d.name.lower())
                    for d in st.dependency_analysis.declared_dependencies
                ],
            ),
            "declared_dependencies_canonical": compute_prf1_from_sequences(
                [
                    canonical_dependency_key(d["ecosystem"], d["name"])
                    for d in m["expected_declared_dependencies"]
                ],
                [
                    canonical_dependency_key(d.ecosystem, d.name)
                    for d in st.dependency_analysis.declared_dependencies
                ],
            ),
            "cycle_files": compute_prf1_from_sequences(
                [(f,) for f in m["expected_cycle_files"]],
                sorted(
                    {
                        (str(f),)
                        for cyc in st.dependency_analysis.circular_dependencies
                        for f in cyc
                    }
                ),
            ),
            "api_endpoints": compute_prf1_from_sequences(
                [(e["http_method"].upper(), e["route_path"]) for e in m["expected_api_endpoints"]],
                [(e.http_method.upper(), e.route_path) for e in eps],
            ),
            "db_entities": compute_prf1_from_sequences(
                [(x,) for x in m["expected_db_entities"]],
                [(e.table_name,) for e in schema.entities],
            ),
            "db_relationships_declared": compute_prf1_from_sequences(
                [
                    (r["source_table"], r["target_table"], True)
                    for r in m["expected_db_relationships"]
                    if r["is_declared"]
                ],
                [
                    (r.source_table, r.target_table, True)
                    for r in schema.relationships
                    if r.is_declared
                ],
            ),
            "security_custom_rule": compute_prf1_from_sequences(
                [(s["file_path"], s["rule_id"]) for s in m["expected_security_findings"]],
                [(f.file_path, f.rule_id) for f in sec.findings],
            ),
        }
        for k, val in metrics.items():
            cap_buckets[k].append(val)
            exact_counts[k].append(val["fp"] == 0 and val["fn"] == 0)
        static_per_repo.append({"dataset_id": m["dataset_id"], "metrics": metrics})

        repo_contexts.append(
            {
                "manifest": m,
                "bounds": {f.path: max(1, f.line_count) for f in idx.files if not f.is_binary},
                "struct_ctx": {
                    "languages": [lang.language for lang in idx.languages],
                    "api_endpoints": [
                        {"http_method": e.http_method, "route_path": e.route_path} for e in eps
                    ],
                    "database_entities": [{"table_name": e.table_name} for e in schema.entities],
                    "security_findings": [{"rule_id": f.rule_id} for f in sec.findings],
                },
                "chunks_legacy": _build_chunk_dicts(b0_emb, rd, idx, st),
                "chunks_b4": _build_chunk_dicts(b4_emb, rd, idx, st),
            }
        )

    cap_aggs = {
        cap: {
            **aggregate_prf1_micro_macro(bucket),
            "repo_exact_match_accuracy": compute_exact_match_accuracy(
                sum(1 for x in exact_counts[cap] if x), len(exact_counts[cap])
            ),
        }
        for cap, bucket in cap_buckets.items()
    }
    _write_json(
        BUNDLE_DIR / "static_regression_s9.json",
        {"per_repository": static_per_repo, "capability_aggregates": cap_aggs},
    )

    def _hist_runner(emb_mod: Any, ag_mod: Any, pass_project: bool = False) -> Any:
        def _run(
            rctx: dict[str, Any], chunks: list[dict[str, Any]], p: dict[str, Any]
        ) -> dict[str, Any]:
            q = p["question"]
            qv = emb_mod.embed_text_deterministic(q)
            rk_kw: dict[str, Any] = {
                "query": q,
                "query_embedding": qv,
                "candidates": chunks,
                "top_k": 6,
            }
            if pass_project:
                rk_kw["project_name"] = rctx["manifest"]["name"]
            ranked = emb_mod.rank_chunks_hybrid(**rk_kw)
            out = ag_mod.run_copilot_agent(
                ag_mod.CopilotAgentInput(
                    question=q,
                    project_name=rctx["manifest"]["name"],
                    chunks=chunks,
                    file_line_bounds=rctx["bounds"],
                    structural_context=rctx["struct_ctx"],
                    allow_code_egress=False,
                    require_external_llm=False,
                )
            )
            did_abst = "Insufficient repository evidence" in out.content and not out.citations
            return {
                "ranked_files": [str(r["file_path"]) for r in ranked],
                "ranked_top6": [
                    {"file_path": str(r["file_path"]), "score": r.get("retrieval_score")}
                    for r in ranked
                ],
                "citations": [
                    {
                        "file_path": c.file_path,
                        "start_line": c.start_line,
                        "end_line": c.end_line,
                        "symbol_name": c.symbol_name,
                        "excerpt": c.excerpt,
                    }
                    for c in out.citations
                ],
                "did_abstain": did_abst,
                "is_partial": "Partial repository evidence" in out.content,
                "evidence_state": getattr(
                    out, "evidence_state", "INSUFFICIENT_EVIDENCE" if did_abst else "ANSWERED"
                ),
                "query_intent": getattr(out, "query_intent", "CODE_BEHAVIOR"),
                "content": out.content,
                "provider": out.provider,
                "egress_used": out.egress_used,
            }

        return _run

    def _b3_runner(
        rctx: dict[str, Any], chunks: list[dict[str, Any]], p: dict[str, Any]
    ) -> dict[str, Any]:
        q_toks = set(b4_emb.extract_query_content_tokens(p["question"]))
        scored = []
        for row in chunks:
            bt = set(
                b4_emb._tokenize(
                    f"{row['file_path']} {row.get('symbol_name') or ''} {row['snippet']}"
                )
            )
            ov = len(q_toks & bt) / len(q_toks) if q_toks else 0.0
            scored.append((ov, row))
        scored.sort(key=lambda x: x[0], reverse=True)
        chosen = [x[1] for x in scored[:4] if x[0] >= 0.25]
        return {
            "ranked_files": [str(x[1]["file_path"]) for x in scored[:6]],
            "ranked_top6": [
                {"file_path": str(x[1]["file_path"]), "score": round(x[0], 4)} for x in scored[:6]
            ],
            "citations": [
                {
                    "file_path": str(c["file_path"]),
                    "start_line": int(c["start_line"]),
                    "end_line": int(c["end_line"]),
                    "symbol_name": c.get("symbol_name"),
                    "excerpt": str(c.get("snippet", ""))[:260],
                }
                for c in chosen
            ],
            "did_abstain": len(chosen) == 0,
            "is_partial": False,
            "evidence_state": "INSUFFICIENT_EVIDENCE" if len(chosen) == 0 else "ANSWERED",
            "query_intent": "CODE_BEHAVIOR",
            "content": (
                "Insufficient repository evidence." if len(chosen) == 0 else "Lexical match."
            ),
            "provider": "LEXICAL_BASELINE_0.25",
            "egress_used": False,
        }

    systems = {
        "B0_stage11b6_exact": _evaluate_system(
            "B0_stage11b6_exact", repo_contexts, "chunks_legacy", _hist_runner(b0_emb, b0_ag)
        ),
        "B1_stage11b7_exact": _evaluate_system(
            "B1_stage11b7_exact", repo_contexts, "chunks_legacy", _hist_runner(b1_emb, b1_ag)
        ),
        "B2_stage11b8_exact": _evaluate_system(
            "B2_stage11b8_exact",
            repo_contexts,
            "chunks_legacy",
            _hist_runner(b2_emb, b2_ag, pass_project=True),
        ),
        "B3_simple_lexical_0.25": _evaluate_system(
            "B3_simple_lexical_0.25", repo_contexts, "chunks_legacy", _b3_runner
        ),
        "B4_stage11b9_full": _evaluate_system(
            "B4_stage11b9_full",
            repo_contexts,
            "chunks_b4",
            _hist_runner(b4_emb, b4_agent, pass_project=True),
            store_full_text=True,
        ),
    }

    _write_json(
        BUNDLE_DIR / "untouched_s9_comparative_results.json",
        {
            "split": "UNTOUCHED_HELD_OUT_S9 (8 fresh repos, 80 prompts — ONE frozen run)",
            "evaluated_utc": datetime.now(UTC).isoformat(),
            "baselines": {
                "B0": B0_COMMIT,
                "B1": B1_COMMIT,
                "B2": B2_COMMIT,
                "B3": "simple_lexical_0.25",
                "B4_manifest": _sha256_file(CONFIG_MANIFEST_PATH),
            },
            "external_llm_calls": 0,
            "systems": systems,
        },
    )

    finished = datetime.now(UTC).isoformat()
    (BUNDLE_DIR / "run_log.txt").write_text(
        f"Stage 11B.9 started: {started}\nFinished: {finished}\n"
        f"Repos: {len(manifests)} | Prompts: {audit['s9_total_prompts']}\n"
        f"Frozen B4: {audit['frozen_b4_verified']}\n"
        f"Zero SHA overlap: {audit['zero_file_sha256_overlap_verified']}\n"
        f"Zero prompt overlap: {audit['zero_prompt_overlap_verified']}\n"
        "External LLM/SMTP/paid calls: 0 | Expenditure: NGN 0\n",
        encoding="utf-8",
    )
    _write_json(
        BUNDLE_DIR / "bundle_manifest.json",
        {
            "stage": "11B.9",
            "git": {
                "head": _git_cmd(["rev-parse", "HEAD"]),
                "tree": _git_cmd(["rev-parse", "HEAD^{tree}"]),
                "branch": _git_cmd(["branch", "--show-current"]),
                "main": _git_cmd(["rev-parse", "main"]),
            },
            "host": {
                "platform": platform.platform(),
                "python": sys.version.split()[0],
                "cpu_count": os.cpu_count(),
                "free_disk_bytes": shutil.disk_usage(ROOT).free,
            },
            "script_sha256s": {
                "scripts/evaluate_stage_11b9.py": _sha256_file(
                    ROOT / "scripts/evaluate_stage_11b9.py"
                ),
            },
            "external_calls": 0,
            "expenditure_ngn": 0,
        },
    )

    for sname, s in systems.items():
        a, r, c, lat = (
            s["abstention"],
            s["retrieval"],
            s["citation_structural"],
            s["latency_ms"],
        )
        fp_s = s["slice_metrics"]["false_premise"]
        dec_s = s["slice_metrics"]["decorator"]
        meta_s = s["slice_metrics"]["metadata"]
        print(
            f"{sname:24s} MRR={r['mrr']} R@1={r['recall_at_1']} "
            f"Abst(P={a['precision']} R={a['recall']} F1={a['f1']} "
            f"{a['tp']}/{a['fp']}/{a['fn']}/{a['tn']}) Cov={s['answerable_coverage']} "
            f"Cites={c['evaluated_citations']} Red={c['redundant_overlapping_pairs']} "
            f"FP={fp_s['correct']}/{fp_s['total']} Dec={dec_s['correct']}/{dec_s['total']} "
            f"Meta={meta_s['correct']}/{meta_s['total']} "
            f"Lat={lat['median']}/{lat['p95']}ms"
        )
    print("\n=== STATIC REGRESSION S9 ===")
    for cap, agg in cap_aggs.items():
        mm = agg["micro"]
        em = agg["repo_exact_match_accuracy"]
        print(
            f"{cap:34s} TP={mm['tp']} FP={mm['fp']} FN={mm['fn']} "
            f"F1={mm['f1']} EM={em['numerator']}/{em['denominator']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
