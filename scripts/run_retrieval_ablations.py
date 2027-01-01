"""Stage 11B.8 comparative retrieval & ablation runner (Development + Validation + Diagnostic).

Recovers verbatim historical implementations via `git show`:
  - B0: bd3331e (Stage 11B.6 baseline)
  - B1: 2200a3f (Stage 11B.7 initial filtering)
  - B2: current Stage 11B.8 working tree (`packages/ai-core/src/ai_core/`)
  - B3: simple IDF-less lexical token-overlap baseline

Never tunes against the fresh Stage 11B.8 untouched held-out split.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
import types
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
from analysis_core.static_analysis.pipeline import run_static_analysis  # noqa: E402

from scripts.run_research_evaluation import (  # noqa: E402
    compute_abstention_metrics,
    compute_mrr,
    compute_retrieval_recall_at_k,
)

B0_COMMIT = "bd3331e899ffc256d7f2a0ff97795757bd11763e"
B1_COMMIT = "2200a3f"


def _git_show(rev: str, rel_path: str) -> str:
    return subprocess.check_output(  # noqa: S603
        ["git", "show", f"{rev}:{rel_path}"],  # noqa: S607
        cwd=str(ROOT),
        text=True,
        encoding="utf-8",
    )


def _load_historical_ai_core(label: str, rev: str) -> tuple[Any, Any]:
    """Load exact embeddings.py and copilot_agent.py from a Git commit in isolated namespace."""
    pkg_name = f"_hist_ai_core_{label}"
    pkg = types.ModuleType(pkg_name)
    pkg.__path__ = []
    sys.modules[pkg_name] = pkg

    # Reuse providers.py (unchanged across B0/B1/B2)
    import ai_core.providers as real_providers

    sys.modules[f"{pkg_name}.providers"] = real_providers

    emb_src = _git_show(rev, "packages/ai-core/src/ai_core/embeddings.py")
    emb_mod = types.ModuleType(f"{pkg_name}.embeddings")
    sys.modules[f"{pkg_name}.embeddings"] = emb_mod
    exec(compile(emb_src, f"{rev}:embeddings.py", "exec"), emb_mod.__dict__)  # noqa: S102

    ag_src = _git_show(rev, "packages/ai-core/src/ai_core/copilot_agent.py")
    ag_src = ag_src.replace("from ai_core.", f"from {pkg_name}.")
    ag_mod = types.ModuleType(f"{pkg_name}.copilot_agent")
    sys.modules[f"{pkg_name}.copilot_agent"] = ag_mod
    exec(compile(ag_src, f"{rev}:copilot_agent.py", "exec"), ag_mod.__dict__)  # noqa: S102
    return emb_mod, ag_mod


def _load_prompt_cases() -> list[dict[str, Any]]:
    """Load all 20 consumed diagnostic prompts (Stage 11B.6 + Stage 11B.7)."""
    cases: list[dict[str, Any]] = []
    manifest_dirs = [
        ("diag_11b6", ROOT / "tests/benchmarks/held_out/manifests"),
        ("diag_11b7", ROOT / "tests/benchmarks/stage_11b7_untouched/manifests"),
    ]
    for group, mdir in manifest_dirs:
        for mp in sorted(mdir.glob("*.json")):
            m = json.loads(mp.read_text("utf-8"))
            repo_dir = ROOT / m["repo_dir"]
            idx = index_repository(repo_dir)
            static_res = run_static_analysis(repo_root=repo_dir, indexed_files=idx.files)
            syms = {
                pr.file_path: [(s.qualified_name, s.start_line, s.end_line) for s in pr.symbols]
                for pr in static_res.parse_results
                if pr.symbols
            }
            chunks = b2_emb.chunk_repository_files(
                repo_root=repo_dir,
                indexed_files=idx.files,
                symbols_by_file=syms,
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
            bounds = {f.path: max(1, f.line_count) for f in idx.files if not f.is_binary}
            for p in m.get("copilot_eval_prompts", []):
                cases.append(
                    {
                        "group": group,
                        "dataset_id": m["dataset_id"],
                        "project_name": m["name"],
                        "prompt_id": p["prompt_id"],
                        "question": p["question"],
                        "expected_files": list(p["expected_files"]),
                        "should_abstain": bool(p["should_abstain"]),
                        "chunks": cdicts,
                        "bounds": bounds,
                    }
                )
    return cases


def _eval_config(
    name: str,
    cases: list[dict[str, Any]],
    runner: Any,
) -> dict[str, Any]:
    r_pairs: list[tuple[list[str], list[str]]] = []
    r1_vals: list[float] = []
    r3_vals: list[float] = []
    abst_pairs: list[tuple[bool, bool]] = []
    total_cites = 0
    ans_answered = 0
    ans_total = 0

    for c in cases:
        ranked_files, cite_files, did_abstain = runner(c)
        r_pairs.append((c["expected_files"], ranked_files))
        r1 = compute_retrieval_recall_at_k(c["expected_files"], ranked_files, 1)
        r3 = compute_retrieval_recall_at_k(c["expected_files"], ranked_files, 3)
        if r1["value"] is not None:
            r1_vals.append(r1["value"])
        if r3["value"] is not None:
            r3_vals.append(r3["value"])
        abst_pairs.append((c["should_abstain"], did_abstain))
        total_cites += len(cite_files)
        if not c["should_abstain"]:
            ans_total += 1
            if not did_abstain:
                ans_answered += 1

    return {
        "config": name,
        "prompts": len(cases),
        "mrr": compute_mrr(r_pairs)["value"],
        "recall_at_1": round(sum(r1_vals) / len(r1_vals), 4) if r1_vals else None,
        "recall_at_3": round(sum(r3_vals) / len(r3_vals), 4) if r3_vals else None,
        "abstention": compute_abstention_metrics(abst_pairs),
        "answer_coverage": round(ans_answered / ans_total, 4) if ans_total else None,
        "total_citations": total_cites,
    }


def main() -> int:
    assert importlib.util.find_spec("ai_core") is not None
    b0_emb, b0_ag = _load_historical_ai_core("b0", B0_COMMIT)
    b1_emb, b1_ag = _load_historical_ai_core("b1", B1_COMMIT)
    cases = _load_prompt_cases()

    def _run_hist(emb_mod: Any, ag_mod: Any) -> Any:
        def _inner(c: dict[str, Any]) -> tuple[list[str], list[str], bool]:
            qv = emb_mod.embed_text_deterministic(c["question"])
            ranked = emb_mod.rank_chunks_hybrid(
                query=c["question"], query_embedding=qv, candidates=c["chunks"], top_k=6
            )
            out = ag_mod.run_copilot_agent(
                ag_mod.CopilotAgentInput(
                    question=c["question"],
                    project_name=c["project_name"],
                    chunks=c["chunks"],
                    file_line_bounds=c["bounds"],
                    allow_code_egress=False,
                )
            )
            did_abst = "Insufficient repository evidence" in out.content and not out.citations
            return (
                [str(r["file_path"]) for r in ranked],
                [ct.file_path for ct in out.citations],
                did_abst,
            )

        return _inner

    def _run_b2_ablation(**kwargs: bool) -> Any:
        enable_secondary = kwargs.pop("enable_secondary_filter", True)
        enable_dedup = kwargs.pop("enable_dedup", True)

        def _inner(c: dict[str, Any]) -> tuple[list[str], list[str], bool]:
            qv = b2_emb.embed_text_deterministic(c["question"])
            ranked = b2_emb.rank_chunks_hybrid(
                query=c["question"],
                query_embedding=qv,
                candidates=c["chunks"],
                top_k=6,
                project_name=c["project_name"],
                **kwargs,
            )
            selected = b2_agent._select_grounded_citations(
                ranked,
                enable_secondary_filter=enable_secondary,
                enable_dedup=enable_dedup,
            )
            max_s = float(selected[0]["retrieval_score"]) if selected else 0.0
            did_abst = (not selected) or (max_s < b2_agent.MIN_EVIDENCE_SCORE)
            return (
                [str(r["file_path"]) for r in ranked],
                [] if did_abst else [str(s["file_path"]) for s in selected],
                did_abst,
            )

        return _inner

    def _run_b3_lexical(c: dict[str, Any]) -> tuple[list[str], list[str], bool]:
        q_toks = set(b2_emb.extract_query_content_tokens(c["question"]))
        scored = []
        for row in c["chunks"]:
            bt = set(
                b2_emb._tokenize(
                    f"{row['file_path']} {row.get('symbol_name') or ''} {row['snippet']}"
                )
            )
            ov = len(q_toks & bt) / len(q_toks) if q_toks else 0.0
            scored.append((ov, row))
        scored.sort(key=lambda x: x[0], reverse=True)
        top = [x[1] for x in scored[:6]]
        cites = [x[1] for x in scored[:4] if x[0] >= 0.25]
        return (
            [str(r["file_path"]) for r in top],
            [str(r["file_path"]) for r in cites],
            len(cites) == 0,
        )

    results = [
        _eval_config("B0_stage11b6_exact", cases, _run_hist(b0_emb, b0_ag)),
        _eval_config("B1_stage11b7_exact", cases, _run_hist(b1_emb, b1_ag)),
        _eval_config("B2_stage11b8_full", cases, _run_b2_ablation()),
        _eval_config("B3_simple_lexical_0.25", cases, _run_b3_lexical),
        _eval_config(
            "B2_minus_stemming", cases, _run_b2_ablation(enable_stemming=False)
        ),
        _eval_config(
            "B2_minus_repo_meta_filter", cases, _run_b2_ablation(enable_repo_meta_filter=False)
        ),
        _eval_config(
            "B2_minus_gated_path_boost", cases, _run_b2_ablation(enable_gated_path_boost=False)
        ),
        _eval_config(
            "B2_minus_eligibility_gate", cases, _run_b2_ablation(enable_eligibility_gate=False)
        ),
        _eval_config(
            "B2_minus_secondary_filter", cases, _run_b2_ablation(enable_secondary_filter=False)
        ),
        _eval_config(
            "B2_minus_dedup", cases, _run_b2_ablation(enable_dedup=False)
        ),
    ]

    emb_path = ROOT / "packages/ai-core/src/ai_core/embeddings.py"
    ag_path = ROOT / "packages/ai-core/src/ai_core/copilot_agent.py"
    manifest = {
        "schema_version": "1.0.0",
        "frozen_date": "2027-01-01",
        "branch": "feat/stage-11b8-evidence-grounding",
        "historical_baselines": {
            "B0_commit": B0_COMMIT,
            "B1_commit": B1_COMMIT,
        },
        "frozen_b2_constants": {
            "MIN_CHUNK_CITATION_SCORE": b2_agent.MIN_CHUNK_CITATION_SCORE,
            "MIN_EVIDENCE_SCORE": b2_agent.MIN_EVIDENCE_SCORE,
            "SECONDARY_SCORE_RATIO": b2_agent.SECONDARY_SCORE_RATIO,
            "PARTIAL_COVERAGE_THRESHOLD": b2_agent.PARTIAL_COVERAGE_THRESHOLD,
        },
        "frozen_source_sha256s": {
            "packages/ai-core/src/ai_core/embeddings.py": hashlib.sha256(
                emb_path.read_bytes()
            ).hexdigest(),
            "packages/ai-core/src/ai_core/copilot_agent.py": hashlib.sha256(
                ag_path.read_bytes()
            ).hexdigest(),
        },
        "ablation_dataset": "20 consumed diagnostic prompts (Stage 11B.6 + Stage 11B.7)",
        "results": results,
    }
    out_path = ROOT / "docs/research/RETRIEVAL_CONFIGURATION_MANIFEST.json"
    out_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    for r in results:
        a = r["abstention"]
        print(
            f"{r['config']:28s} MRR={r['mrr']} R@1={r['recall_at_1']} "
            f"Abst(P={a['precision']} R={a['recall']} F1={a['f1']} "
            f"TP={a['tp']} FP={a['fp']} FN={a['fn']} TN={a['tn']}) "
            f"Cov={r['answer_coverage']} Cites={r['total_citations']}"
        )
    print("MANIFEST_SHA256=", hashlib.sha256(out_path.read_bytes()).hexdigest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
