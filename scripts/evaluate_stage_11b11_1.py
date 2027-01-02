"""Stage 11B.11.1 fresh independent 5-repo / 50-unique-prompt evaluation (B5 vs B5.1 vs B5.2).

Strictly static, defensive, reproducible, and zero-egress (LOCAL_EXTRACTIVE only, ₦0):
  - Asserts exact SHA-256 digests of frozen B5.2 (B5_2_CONFIGURATION_MANIFEST.json).
  - Loads B5 (41f8b5c) and B5.1 (ece8f47) verbatim via `git show` into isolated temp dirs.
  - Verifies zero repo/SHA overlap with ALL prior dataset registries (v1-v6) and zero
    duplicate question strings among the 50 pre-registered prompts.
  - Persists FULL response_text for all 150 responses so claim evaluation is auditable.
  - Uses scripts/research_claim_evaluator.py to keep structural citation validity strictly
    separate from atomic factual claim support (unreviewed prose marked NOT_EVALUATED).
  - Never executes third-party repository code or installs third-party dependencies.
"""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import math
import statistics
import subprocess
import sys
import tempfile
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

from ai_core import (  # noqa: E402
    CopilotAgentInput,
    chunk_repository_files,
    embed_text_deterministic,
    run_copilot_agent,
)
from ai_core.embeddings import clear_retrieval_index_cache  # noqa: E402
from analysis_core.ingestion.indexer import index_repository  # noqa: E402
from analysis_core.static_analysis.pipeline import run_static_analysis  # noqa: E402

from scripts.research_claim_evaluator import (  # noqa: E402
    classify_citation_relevance,
    extract_atomic_claims,
    summarize_claim_metrics,
)
from scripts.run_research_evaluation import compute_abstention_metrics  # noqa: E402

RW_DIR = ROOT / "scratch" / "stage11b11_1_rw_tmp"
OUT_DIR = ROOT / "docs" / "research" / "evidence" / "stage-11b11-1-2027-01-02"
WORKSHEET_CSV = (
    ROOT / "docs" / "research" / "human_review" / "STAGE_11B_11_1_FRESH_CLAIM_REVIEW_WORKSHEET.csv"
)
B5_2_MANIFEST = ROOT / "docs" / "research" / "B5_2_CONFIGURATION_MANIFEST.json"

B5_COMMIT = "41f8b5c2ec7188da8ff55249af2efdb742072c85"
B5_1_COMMIT = "ece8f477967e6af8b037b1cbf3878bced3f801bb"


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil(pct * len(ordered)) - 1))
    return round(ordered[idx], 2)


def _norm_pkg(name: str) -> str:
    import re

    return re.sub(r"[-_.]+", "-", name.strip().lower())


def _load_git_ai_module(tmp_root: Path, pkg_name: str, commit: str) -> tuple[Any, Any]:
    pkg_dir = tmp_root / pkg_name
    pkg_dir.mkdir(parents=True, exist_ok=True)
    fake_pkg = types.ModuleType(pkg_name)
    fake_pkg.__path__ = [str(pkg_dir)]
    sys.modules[pkg_name] = fake_pkg

    git_bin = __import__("shutil").which("git") or "git"
    for fname in ("embeddings.py", "copilot_agent.py"):
        raw = subprocess.check_output(  # noqa: S603
            [git_bin, "show", f"{commit}:packages/ai-core/src/ai_core/{fname}"],
            cwd=ROOT,
        )
        text = raw.decode("utf-8").replace(
            "from ai_core.embeddings import", f"from {pkg_name}.embeddings import"
        )
        (pkg_dir / fname).write_text(text, encoding="utf-8")

    spec_e = importlib.util.spec_from_file_location(
        f"{pkg_name}.embeddings", pkg_dir / "embeddings.py"
    )
    assert spec_e and spec_e.loader
    mod_e = importlib.util.module_from_spec(spec_e)
    sys.modules[f"{pkg_name}.embeddings"] = mod_e
    spec_e.loader.exec_module(mod_e)

    spec_c = importlib.util.spec_from_file_location(
        f"{pkg_name}.copilot_agent", pkg_dir / "copilot_agent.py"
    )
    assert spec_c and spec_c.loader
    mod_c = importlib.util.module_from_spec(spec_c)
    sys.modules[f"{pkg_name}.copilot_agent"] = mod_c
    spec_c.loader.exec_module(mod_c)

    return mod_e, mod_c


def _count_overlaps(cites: list[dict[str, Any]]) -> int:
    by_f: dict[str, list[tuple[int, int]]] = {}
    overlaps = 0
    for c in cites:
        s, e = int(c["start_line"]), int(c["end_line"])
        for ps, pe in by_f.get(c["file_path"], []):
            if s <= pe and e >= ps:
                overlaps += 1
                break
        by_f.setdefault(c["file_path"], []).append((s, e))
    return overlaps


def _check_leakage(gt: dict[str, Any], meta: dict[str, Any]) -> dict[str, Any]:
    prior_repos: set[str] = set()
    prior_shas: set[str] = set()
    for reg in sorted((ROOT / "docs" / "research").glob("DATASET_REGISTRY*.json")):
        if reg.name == "DATASET_REGISTRY_V7.json":
            continue
        data = json.loads(reg.read_text(encoding="utf-8"))
        for entry in data.get("datasets", []):
            fn = entry.get("full_name") or entry.get("repo") or entry.get("dataset_id")
            if fn:
                prior_repos.add(str(fn).lower())
            rev = entry.get("revision") or entry.get("commit_sha")
            if rev:
                prior_shas.add(str(rev).lower())

    overlap_repos = [
        r["full_name"] for r in gt["repositories"] if r["full_name"].lower() in prior_repos
    ]
    overlap_shas = [
        meta[r["repo_key"]]["commit_sha"]
        for r in gt["repositories"]
        if meta[r["repo_key"]]["commit_sha"].lower() in prior_shas
    ]
    questions = [p["question"].strip().lower() for r in gt["repositories"] for p in r["prompts"]]
    dup_questions = len(questions) - len(set(questions))
    return {
        "checked_date": datetime.now(UTC).isoformat(),
        "prior_registries_checked": [
            r.name
            for r in sorted((ROOT / "docs" / "research").glob("DATASET_REGISTRY*.json"))
            if r.name != "DATASET_REGISTRY_V7.json"
        ],
        "prior_repo_count": len(prior_repos),
        "repo_overlap_count": len(overlap_repos),
        "repo_overlaps": overlap_repos,
        "sha_overlap_count": len(overlap_shas),
        "sha_overlaps": overlap_shas,
        "total_questions": len(questions),
        "unique_questions": len(set(questions)),
        "duplicate_question_count": dup_questions,
        "clean": (len(overlap_repos) == 0 and len(overlap_shas) == 0 and dup_questions == 0),
    }


def _aggregate_system(
    records: list[dict[str, Any]],
    claim_records: list[Any],
    warm_latencies_ms: list[float] | None = None,
) -> dict[str, Any]:
    core_pairs = [
        (bool(r["should_abstain"]), bool(r["did_abstain"]))
        for r in records
        if r["slice"] not in {"partial_evidence", "ambiguous"}
    ]
    abst = compute_abstention_metrics(core_pairs)

    ans_recs = [
        r
        for r in records
        if r["slice"] not in {"partial_evidence", "ambiguous"} and not r["should_abstain"]
    ]
    fp_recs = [
        r for r in records if r["slice"] in {"false_premise", "entity_anchored_false_premise"}
    ]
    part_recs = [r for r in records if r["slice"] == "partial_evidence"]
    amb_recs = [r for r in records if r["slice"] == "ambiguous"]

    total_cites = sum(len(r["citations"]) for r in records)
    valid_cites = sum(r["valid_citations"] for r in records)
    exp_match_cites = sum(r["expected_file_match_citations"] for r in records)
    overlap_cites = sum(r["overlapping_citations"] for r in records)
    rel_counts: dict[str, int] = {}
    for r in records:
        for lbl in r["citation_relevance_labels"]:
            rel_counts[lbl] = rel_counts.get(lbl, 0) + 1

    prov_ok = sum(
        1 for r in records if r["provider"] == "LOCAL_EXTRACTIVE" and not r["egress_used"]
    )
    cold_lat = [float(r["latency_ms"]) for r in records]
    claim_summary = summarize_claim_metrics(claim_records)

    return {
        "total_prompts": len(records),
        "core_abstention": abst,
        "answer_coverage": {
            "sufficient_answered": sum(
                1
                for r in ans_recs
                if r["evidence_state"] == "SUFFICIENT_EVIDENCE" and len(r["citations"]) > 0
            ),
            "partial_answered": sum(
                1 for r in ans_recs if r["evidence_state"] == "PARTIAL_EVIDENCE"
            ),
            "wrongly_abstained": sum(1 for r in ans_recs if r["did_abstain"]),
            "total_answerable": len(ans_recs),
        },
        "false_premise_rejection": {
            "rejected_abstained": sum(1 for r in fp_recs if r["did_abstain"]),
            "partial_or_caveated": sum(
                1 for r in fp_recs if r["evidence_state"] == "PARTIAL_EVIDENCE"
            ),
            "answered_without_abstaining": sum(
                1 for r in fp_recs if r["evidence_state"] == "SUFFICIENT_EVIDENCE"
            ),
            "total": len(fp_recs),
        },
        "partial_evidence_slice": {
            "total": len(part_recs),
            "partial_state": sum(
                1 for r in part_recs if r["evidence_state"] == "PARTIAL_EVIDENCE"
            ),
            "abstained": sum(1 for r in part_recs if r["did_abstain"]),
            "sufficient_state": sum(
                1 for r in part_recs if r["evidence_state"] == "SUFFICIENT_EVIDENCE"
            ),
        },
        "ambiguous_slice": {
            "total": len(amb_recs),
            "abstained": sum(1 for r in amb_recs if r["did_abstain"]),
            "partial_state": sum(1 for r in amb_recs if r["evidence_state"] == "PARTIAL_EVIDENCE"),
            "sufficient_state": sum(
                1 for r in amb_recs if r["evidence_state"] == "SUFFICIENT_EVIDENCE"
            ),
        },
        "citations": {
            "valid": valid_cites,
            "total": total_cites,
            "structural_validity_rate": round(valid_cites / total_cites, 4) if total_cites else 1.0,
            "expected_file_match_count": exp_match_cites,
            "expected_file_match_rate": (
                round(exp_match_cites / total_cites, 4) if total_cites else 1.0
            ),
            "overlapping_redundant_count": overlap_cites,
            "relevance_breakdown": rel_counts,
        },
        "atomic_claims": claim_summary,
        "provider_attribution_accuracy": {
            "correct": prov_ok,
            "total": len(records),
            "rate": round(prov_ok / len(records), 4) if records else 1.0,
        },
        "latency_cold_ms": {
            "n": len(cold_lat),
            "median": round(statistics.median(cold_lat), 2) if cold_lat else 0.0,
            "p95": _percentile(cold_lat, 0.95),
            "max": round(max(cold_lat), 2) if cold_lat else 0.0,
        },
        "latency_warm_ms": {
            "n": len(warm_latencies_ms or []),
            "median": (
                round(statistics.median(warm_latencies_ms), 2) if warm_latencies_ms else 0.0
            ),
            "p95": _percentile(warm_latencies_ms or [], 0.95),
            "max": round(max(warm_latencies_ms), 2) if warm_latencies_ms else 0.0,
        },
    }


def _eval_single_call(
    *,
    system_id: str,
    repo_entry: dict[str, Any],
    commit_sha: str,
    prompt: dict[str, Any],
    runner: Any,
    input_cls: Any,
    cdicts: list[dict[str, Any]],
    bounds: dict[str, int],
    sctx: dict[str, Any],
    snippets_by_path: dict[str, str],
    cache_scope: str | None = None,
) -> tuple[dict[str, Any], list[Any]]:
    import time

    kwargs: dict[str, Any] = {
        "question": prompt["question"],
        "project_name": repo_entry["full_name"],
        "chunks": cdicts,
        "file_line_bounds": bounds,
        "structural_context": sctx,
        "allow_code_egress": False,
    }
    if cache_scope is not None:
        kwargs["cache_scope"] = cache_scope

    t0 = time.perf_counter()
    out = runner(input_cls(**kwargs))
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    cites = [
        {
            "file_path": c.file_path,
            "start_line": c.start_line,
            "end_line": c.end_line,
            "symbol_name": c.symbol_name,
        }
        for c in out.citations
    ]
    did_abst = out.evidence_state == "INSUFFICIENT_EVIDENCE" and len(cites) == 0
    valid_c = sum(
        1
        for c in cites
        if c["file_path"] in bounds
        and 1 <= c["start_line"] <= c["end_line"] <= bounds[c["file_path"]]
    )
    exp_files = prompt["expected_files"]
    exp_match_c = sum(1 for c in cites if exp_files and c["file_path"] in exp_files)
    rel_labels = [
        classify_citation_relevance(
            citation=c,
            expected_files=exp_files,
            prompt_slice=prompt["slice"],
            related_source_files=prompt.get("related_source_files", ()),
        )
        for c in cites
    ]

    response_id = f"{system_id}:{prompt['prompt_id']}"
    record = {
        "response_id": response_id,
        "system_id": system_id,
        "repo_key": repo_entry["repo_key"],
        "full_name": repo_entry["full_name"],
        "commit_sha": commit_sha,
        "prompt_id": prompt["prompt_id"],
        "slice": prompt["slice"],
        "question": prompt["question"],
        "should_abstain": prompt["should_abstain"],
        "expected_state": prompt.get("expected_state", ""),
        "expected_files": exp_files,
        "did_abstain": did_abst,
        "evidence_state": out.evidence_state,
        "response_state": out.response_state,
        "query_intent": getattr(out, "query_intent", None),
        "provider": out.provider,
        "egress_used": bool(getattr(out, "egress_used", False)),
        "citations": cites,
        "valid_citations": valid_c,
        "expected_file_match_citations": exp_match_c,
        "overlapping_citations": _count_overlaps(cites),
        "citation_relevance_labels": rel_labels,
        "latency_ms": latency_ms,
        "response_text": out.content,
    }
    claims = extract_atomic_claims(
        response_text=out.content,
        citations=cites,
        question_id=prompt["prompt_id"],
        repository_id=repo_entry["full_name"],
        repository_revision=commit_sha,
        system_configuration=system_id,
        response_id=response_id,
        file_line_bounds=bounds,
        chunk_snippets_by_path=snippets_by_path,
        structural_context=sctx,
        should_abstain=prompt["should_abstain"],
        expected_state=prompt.get("expected_state", ""),
    )
    return record, claims


def main() -> int:
    b52_cfg = json.loads(B5_2_MANIFEST.read_text(encoding="utf-8"))
    for rel, exp in b52_cfg["frozen_source_sha256s"].items():
        act = _sha256_file(ROOT / rel)
        if act != exp:
            raise RuntimeError(f"FROZEN B5.2 HASH MISMATCH: {rel} exp={exp} act={act}")
    print("B5_2_FREEZE_VERIFIED: 7/7 files match", flush=True)

    meta = json.loads((RW_DIR / "repos_meta.json").read_text(encoding="utf-8"))
    gt = json.loads((OUT_DIR / "fresh_s11_1_ground_truth.json").read_text(encoding="utf-8"))

    leakage = _check_leakage(gt, meta)
    (OUT_DIR / "fresh_s11_1_leakage_audit.json").write_text(
        json.dumps(leakage, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"LEAKAGE_AUDIT: clean={leakage['clean']} dups={leakage['duplicate_question_count']}",
        flush=True,
    )
    if not leakage["clean"]:
        raise RuntimeError(f"Leakage detected: {leakage}")

    b5_records: list[dict[str, Any]] = []
    b51_records: list[dict[str, Any]] = []
    b52_records: list[dict[str, Any]] = []
    b52_warm_ms: list[float] = []
    all_claims: list[dict[str, Any]] = []
    ep_stats: list[dict[str, Any]] = []
    dep_stats: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory() as td:
        _, b5_mod = _load_git_ai_module(Path(td), "eval_b5_ai", B5_COMMIT)
        _, b51_mod = _load_git_ai_module(Path(td), "eval_b51_ai", B5_1_COMMIT)
        print("LOADED B5 (41f8b5c) and B5.1 (ece8f47) verbatim via git show", flush=True)

        for repo_entry in gt["repositories"]:
            rk = repo_entry["repo_key"]
            rm = meta[rk]
            rdir = Path(rm["extracted_dir"])
            commit_sha = rm["commit_sha"]

            idx = index_repository(rdir)
            st = run_static_analysis(repo_root=rdir, indexed_files=idx.files)

            # Entry-point accuracy (Top-1, Top-3, Recall@K)
            non_tst_ex = [
                e.file_path
                for e in st.entrypoints
                if e.category not in {"TEST_ENTRYPOINT", "EXAMPLE_ENTRYPOINT", "DEVELOPMENT_SCRIPT"}
            ]
            exp_ep = set(repo_entry["expected_entrypoint_files"])
            ep_stats.append(
                {
                    "repo_key": rk,
                    "expected": sorted(exp_ep),
                    "top_1_match": bool(non_tst_ex and non_tst_ex[0] in exp_ep),
                    "top_3_match": bool(exp_ep & set(non_tst_ex[:3])),
                    "recall_at_5": (
                        round(len(exp_ep & set(non_tst_ex[:5])) / len(exp_ep), 4)
                        if exp_ep
                        else 1.0
                    ),
                    "detected_top_5": [
                        {
                            "file_path": e.file_path,
                            "category": e.category,
                            "evidence": e.evidence,
                            "rationale": getattr(e, "rationale", None),
                        }
                        for e in st.entrypoints[:5]
                    ],
                }
            )

            # Runtime + PEP 735 dependency accuracy and non-promotion invariant
            manifest_name = repo_entry["expected_dep_manifest"]
            exp_rt = {_norm_pkg(d) for d in repo_entry["expected_direct_runtime_deps"]}
            act_rt = {
                _norm_pkg(d.canonical_name or d.name)
                for d in st.dependency_analysis.declared_dependencies
                if d.manifest_path == manifest_name
                and d.is_direct is not False
                and d.dependency_type == "DIRECT"
            }
            exp_pep735 = {
                _norm_pkg(g): {_norm_pkg(p) for p in pkgs}
                for g, pkgs in repo_entry.get("expected_pep735_groups", {}).items()
            }
            act_pep735: dict[str, set[str]] = {}
            promoted_pep735: list[str] = []
            for d in st.dependency_analysis.declared_dependencies:
                grp = getattr(d, "dependency_group", None)
                if d.manifest_path == manifest_name and grp:
                    base_grp = _norm_pkg(grp.split("<-", 1)[0])
                    pkg_norm = _norm_pkg(d.canonical_name or d.name)
                    act_pep735.setdefault(base_grp, set()).add(pkg_norm)
                    if d.dependency_type == "DIRECT":
                        promoted_pep735.append(f"{grp}:{d.name}")

            pep_tp = sum(
                len(exp_pep735.get(g, set()) & act_pep735.get(g, set())) for g in exp_pep735
            )
            pep_fp = sum(
                len(act_pep735.get(g, set()) - exp_pep735.get(g, set()))
                for g in set(exp_pep735) | set(act_pep735)
            )
            pep_fn = sum(
                len(exp_pep735.get(g, set()) - act_pep735.get(g, set())) for g in exp_pep735
            )

            dep_stats.append(
                {
                    "repo_key": rk,
                    "manifest": manifest_name,
                    "runtime": {
                        "expected": sorted(exp_rt),
                        "extracted": sorted(act_rt),
                        "tp": len(exp_rt & act_rt),
                        "fp": len(act_rt - exp_rt),
                        "fn": len(exp_rt - act_rt),
                    },
                    "pep735_groups": {
                        "expected_groups": {k: sorted(v) for k, v in exp_pep735.items()},
                        "extracted_groups": {k: sorted(v) for k, v in act_pep735.items()},
                        "tp": pep_tp,
                        "fp": pep_fp,
                        "fn": pep_fn,
                        "promoted_to_direct_violations": promoted_pep735,
                    },
                }
            )

            syms = {
                pr.file_path: [(s.qualified_name, s.start_line, s.end_line) for s in pr.symbols]
                for pr in st.parse_results
                if pr.symbols
            }
            chunks = chunk_repository_files(
                repo_root=rdir, indexed_files=idx.files, symbols_by_file=syms
            )
            cdicts = [
                {
                    "file_path": c.file_path,
                    "start_line": c.start_line,
                    "end_line": c.end_line,
                    "symbol_name": c.symbol_name,
                    "snippet": c.chunk_text,
                    "source_type": c.metadata.get("source_type"),
                    "embedding": embed_text_deterministic(c.chunk_text),
                }
                for c in chunks
            ]
            bounds = {f.path: max(1, f.line_count) for f in idx.files if not f.is_binary}
            snippets_by_path: dict[str, str] = {}
            for cd in cdicts:
                snippets_by_path[cd["file_path"]] = (
                    snippets_by_path.get(cd["file_path"], "") + "\n" + cd["snippet"]
                )
            sctx = {
                "languages": [lg.language for lg in idx.languages],
                "entrypoints": [
                    {"file_path": e.file_path, "category": e.category, "evidence": e.evidence}
                    for e in st.entrypoints
                ],
            }

            # Cold run per repo (no cache reused across systems)
            for p in repo_entry["prompts"]:
                r5, c5 = _eval_single_call(
                    system_id="B5",
                    repo_entry=repo_entry,
                    commit_sha=commit_sha,
                    prompt=p,
                    runner=b5_mod.run_copilot_agent,
                    input_cls=b5_mod.CopilotAgentInput,
                    cdicts=cdicts,
                    bounds=bounds,
                    sctx=sctx,
                    snippets_by_path=snippets_by_path,
                )
                b5_records.append(r5)
                all_claims.extend(c5)

                r51, c51 = _eval_single_call(
                    system_id="B5.1",
                    repo_entry=repo_entry,
                    commit_sha=commit_sha,
                    prompt=p,
                    runner=b51_mod.run_copilot_agent,
                    input_cls=b51_mod.CopilotAgentInput,
                    cdicts=cdicts,
                    bounds=bounds,
                    sctx=sctx,
                    snippets_by_path=snippets_by_path,
                )
                b51_records.append(r51)
                all_claims.extend(c51)

                clear_retrieval_index_cache()
                r52, c52 = _eval_single_call(
                    system_id="B5.2",
                    repo_entry=repo_entry,
                    commit_sha=commit_sha,
                    prompt=p,
                    runner=run_copilot_agent,
                    input_cls=CopilotAgentInput,
                    cdicts=cdicts,
                    bounds=bounds,
                    sctx=sctx,
                    snippets_by_path=snippets_by_path,
                    cache_scope=None,
                )
                b52_records.append(r52)
                all_claims.extend(c52)

            # Warm cached pass for B5.2 (same repo scope across its 10 prompts)
            clear_retrieval_index_cache()
            scope = f"eval-ws:{rk}:{commit_sha[:12]}"
            for idx_p, p in enumerate(repo_entry["prompts"]):
                rw, _ = _eval_single_call(
                    system_id="B5.2_warm",
                    repo_entry=repo_entry,
                    commit_sha=commit_sha,
                    prompt=p,
                    runner=run_copilot_agent,
                    input_cls=CopilotAgentInput,
                    cdicts=cdicts,
                    bounds=bounds,
                    sctx=sctx,
                    snippets_by_path=snippets_by_path,
                    cache_scope=scope,
                )
                if idx_p > 0:
                    b52_warm_ms.append(float(rw["latency_ms"]))

            print(
                f"DONE repo={rk} chunks={len(cdicts)} prompts={len(repo_entry['prompts'])}",
                flush=True,
            )

    summary_b5 = _aggregate_system(
        b5_records, [c for c in all_claims if c.system_configuration == "B5"]
    )
    summary_b51 = _aggregate_system(
        b51_records, [c for c in all_claims if c.system_configuration == "B5.1"]
    )
    summary_b52 = _aggregate_system(
        b52_records,
        [c for c in all_claims if c.system_configuration == "B5.2"],
        warm_latencies_ms=b52_warm_ms,
    )

    rt_tp = sum(d["runtime"]["tp"] for d in dep_stats)
    rt_fp = sum(d["runtime"]["fp"] for d in dep_stats)
    rt_fn = sum(d["runtime"]["fn"] for d in dep_stats)
    pep_tp_all = sum(d["pep735_groups"]["tp"] for d in dep_stats)
    pep_fp_all = sum(d["pep735_groups"]["fp"] for d in dep_stats)
    pep_fn_all = sum(d["pep735_groups"]["fn"] for d in dep_stats)

    def _prf(tp: int, fp: int, fn: int) -> dict[str, Any]:
        p = tp / (tp + fp) if (tp + fp) else 1.0
        r = tp / (tp + fn) if (tp + fn) else 1.0
        f1 = (2 * p * r / (p + r)) if (p + r) else 1.0
        return {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": round(p, 4),
            "recall": round(r, 4),
            "f1": round(f1, 4),
        }

    full_payload = {
        "schema_version": "1.0.0",
        "evaluated_date": datetime.now(UTC).isoformat(),
        "b5_commit": B5_COMMIT,
        "b5_1_commit": B5_1_COMMIT,
        "b5_2_manifest_sha256": _sha256_file(B5_2_MANIFEST),
        "leakage_clean": leakage["clean"],
        "summary": {
            "B5": summary_b5,
            "B5.1": summary_b51,
            "B5.2": summary_b52,
        },
        "entrypoint_accuracy": {
            "top_1_hits": sum(1 for e in ep_stats if e["top_1_match"]),
            "top_3_hits": sum(1 for e in ep_stats if e["top_3_match"]),
            "total_repos": len(ep_stats),
            "per_repo": ep_stats,
        },
        "dependency_accuracy": {
            "runtime_direct": _prf(rt_tp, rt_fp, rt_fn),
            "pep735_groups": _prf(pep_tp_all, pep_fp_all, pep_fn_all),
            "promoted_to_direct_violations_total": sum(
                len(d["pep735_groups"]["promoted_to_direct_violations"]) for d in dep_stats
            ),
            "per_repo": dep_stats,
        },
        "responses": {
            "B5": b5_records,
            "B5.1": b51_records,
            "B5.2": b52_records,
        },
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    res_path = OUT_DIR / "fresh_s11_1_evaluation_results.json"
    res_path.write_text(json.dumps(full_payload, indent=2) + "\n", encoding="utf-8")

    all_claims_dicts = [c.to_dict() for c in all_claims]
    claims_path = OUT_DIR / "fresh_s11_1_atomic_claims.json"
    claims_path.write_text(json.dumps(all_claims_dicts, indent=2) + "\n", encoding="utf-8")

    # Generate blank anonymized human-review worksheet (0 human ratings populated)
    WORKSHEET_CSV.parent.mkdir(parents=True, exist_ok=True)
    with WORKSHEET_CSV.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            [
                "claim_id",
                "question_id",
                "repository_id",
                "repository_revision",
                "system_blind_id",
                "claim_text",
                "cited_source_references",
                "auto_status",
                "human_reviewer_1_label",
                "human_reviewer_2_label",
                "adjudicated_label",
                "notes",
            ]
        )
        for c in all_claims_dicts:
            writer.writerow(
                [
                    c["claim_id"],
                    c["question_id"],
                    c["repository_id"],
                    c["repository_revision"][:12],
                    hashlib.sha256(c["system_configuration"].encode()).hexdigest()[:6],
                    c["claim_text"],
                    ";".join(c["cited_source_references"]),
                    c["support_classification"],
                    "",
                    "",
                    "",
                    "",
                ]
            )

    # Generate SHA256SUMS.txt over all files in OUT_DIR (excluding itself)
    sums_lines = []
    for f in sorted(OUT_DIR.iterdir()):
        if f.is_file() and f.name != "SHA256SUMS.txt":
            sums_lines.append(f"{_sha256_file(f)}  {f.name}")
    (OUT_DIR / "SHA256SUMS.txt").write_text("\n".join(sums_lines) + "\n", encoding="utf-8")

    print("EVAL_SUMMARY_COMPACT:", flush=True)
    print(json.dumps(full_payload["summary"], indent=2), flush=True)
    ep_compact = {k: v for k, v in full_payload["entrypoint_accuracy"].items() if k != "per_repo"}
    dep_compact = {k: v for k, v in full_payload["dependency_accuracy"].items() if k != "per_repo"}
    print("ENTRYPOINT:", json.dumps(ep_compact), flush=True)
    print("DEPS:", json.dumps(dep_compact), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
