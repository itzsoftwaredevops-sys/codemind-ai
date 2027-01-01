"""Independent read-only metric reconciliation across Stage 11B.6, 11B.7, and 11B.8.

Recomputes P, R, F1, MRR, Recall@1/3/6, abstention confusion matrices, coverage,
citation redundancy, structural validity, semantic citation support, atomic factual
claim counts (strictly separated from citation counts), and latency stats directly
from raw per-question / per-repository JSON evidence.

Never modifies historical evidence bundles.
"""

from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
EVID_ROOT = ROOT / "docs" / "research" / "evidence"
S6 = EVID_ROOT / "stage-11b6-2027-01-01"
S7 = EVID_ROOT / "stage-11b7-2027-01-01"
S8 = EVID_ROOT / "stage-11b8-2027-01-01"


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _dedup(seq: list[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for item in seq:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def _prf(tp: int, fp: int, fn: int) -> tuple[float | None, float | None, float | None]:
    p = round(tp / (tp + fp), 4) if (tp + fp) else None
    r = round(tp / (tp + fn), 4) if (tp + fn) else None
    f1 = (
        round(2 * p * r / (p + r), 4)
        if (p is not None and r is not None and (p + r) > 0)
        else None
    )
    return p, r, f1


def _count_atomic_factual_claims(answer_text: str, did_abstain: bool) -> dict[str, int]:
    """Count distinct declarative factual claim lines emitted in LOCAL_EXTRACTIVE output.

    Each `- ` bullet under `Most Relevant Code Locations:` is 1 location claim;
    each `- ` bullet under `Persisted Static Intelligence Summary:` is 1 structural fact claim.
    Abstention / framing header lines are excluded from factual claim counts.
    """
    if did_abstain:
        return {"location_claims": 0, "structural_fact_claims": 0, "total_atomic_claims": 0}
    section = ""
    loc_claims = 0
    struct_claims = 0
    for raw in answer_text.splitlines():
        line = raw.strip()
        if "Most Relevant Code Locations:" in line:
            section = "loc"
            continue
        if "Persisted Static Intelligence Summary:" in line:
            section = "struct"
            continue
        if line.startswith("- "):
            if section == "loc":
                loc_claims += 1
            elif section == "struct":
                struct_claims += 1
    return {
        "location_claims": loc_claims,
        "structural_fact_claims": struct_claims,
        "total_atomic_claims": loc_claims + struct_claims,
    }


def _recompute_s8_system(sys_name: str, sys_data: dict[str, Any]) -> dict[str, Any]:
    prompts = sys_data["prompts"]
    exp_map = {
        p["prompt_id"]: p["expected_files"]
        for p in _load(S8 / "untouched_comparative_results.json")["systems"]["B2_stage11b8_full"][
            "prompts"
        ]
    }
    tp = fp = fn = tn = 0
    rrs: list[float] = []
    r1s: list[float] = []
    r3s: list[float] = []
    r6s: list[float] = []
    cites_tot = 0
    redund = 0
    lats: list[float] = []
    ans_ok = ans_tot = 0

    for p in prompts:
        exp = set(exp_map[p["prompt_id"]])
        should = bool(p["should_abstain"])
        did = bool(p["did_abstain"])
        if should and did:
            tp += 1
        elif (not should) and did:
            fp += 1
        elif should and (not did):
            fn += 1
        else:
            tn += 1
        if not should:
            ans_tot += 1
            if not did:
                ans_ok += 1

        ranked = _dedup([r["file_path"] for r in p.get("ranked_top6", [])])
        if exp:
            rr = 0.0
            for idx, fpath in enumerate(ranked, start=1):
                if fpath in exp:
                    rr = 1.0 / idx
                    break
            rrs.append(rr)
            r1s.append(round(len(exp & set(ranked[:1])) / len(exp), 4))
            r3s.append(round(len(exp & set(ranked[:3])) / len(exp), 4))
            r6s.append(round(len(exp & set(ranked[:6])) / len(exp), 4))

        cs = p.get("citations", [])
        cites_tot += len(cs)
        for i in range(len(cs)):
            for j in range(i + 1, len(cs)):
                a, b = cs[i], cs[j]
                if a["file_path"] == b["file_path"]:
                    if int(a["start_line"]) <= int(b["end_line"]) and int(b["start_line"]) <= int(
                        a["end_line"]
                    ):
                        redund += 1
        lats.append(float(p["latency_ms"]))

    p_val, r_val, f1_val = _prf(tp, fp, fn)
    s_lats = sorted(lats)
    p95 = s_lats[min(len(s_lats) - 1, int(round(0.95 * (len(s_lats) - 1))))]
    recomputed = {
        "n_prompts": len(prompts),
        "n_non_empty_expected": len(rrs),
        "mrr": round(sum(rrs) / len(rrs), 4),
        "recall_at_1": round(sum(r1s) / len(r1s), 4),
        "recall_at_3": round(sum(r3s) / len(r3s), 4),
        "recall_at_6": round(sum(r6s) / len(r6s), 4),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": p_val,
        "recall": r_val,
        "f1": f1_val,
        "coverage": round(ans_ok / ans_tot, 4),
        "citations": cites_tot,
        "redundancy": redund,
        "lat_median": round(statistics.median(s_lats), 2),
        "lat_p95": round(p95, 2),
        "lat_mean": round(statistics.mean(s_lats), 2),
    }

    reported_a = sys_data["abstention"]
    reported_r = sys_data["retrieval"]
    reported_c = sys_data["citation_structural"]
    reported_l = sys_data["latency_ms"]
    diffs: list[str] = []
    checks = [
        ("mrr", recomputed["mrr"], reported_r["mrr"]),
        ("recall_at_1", recomputed["recall_at_1"], reported_r["recall_at_1"]),
        ("recall_at_3", recomputed["recall_at_3"], reported_r["recall_at_3"]),
        ("recall_at_6", recomputed["recall_at_6"], reported_r["recall_at_6"]),
        ("tp", recomputed["tp"], reported_a["tp"]),
        ("fp", recomputed["fp"], reported_a["fp"]),
        ("fn", recomputed["fn"], reported_a["fn"]),
        ("tn", recomputed["tn"], reported_a["tn"]),
        ("precision", recomputed["precision"], reported_a["precision"]),
        ("recall", recomputed["recall"], reported_a["recall"]),
        ("f1", recomputed["f1"], reported_a["f1"]),
        ("coverage", recomputed["coverage"], sys_data["answerable_coverage"]),
        ("citations", recomputed["citations"], reported_c["evaluated_citations"]),
        ("redundancy", recomputed["redundancy"], reported_c["redundant_overlapping_pairs"]),
        ("lat_median", recomputed["lat_median"], reported_l["median"]),
        ("lat_p95", recomputed["lat_p95"], reported_l["p95"]),
        ("lat_mean", recomputed["lat_mean"], reported_l["mean"]),
    ]
    for label, a, b in checks:
        if a != b:
            diffs.append(f"{label}: recomputed={a} vs reported={b}")
    return {"system": sys_name, "recomputed": recomputed, "diffs": diffs}


def main() -> int:
    # 1. Reconcile Stage 11B.6
    s6_ai = _load(S6 / "ai_citation_review.json")
    s6_prompts = s6_ai["prompts"]
    s6_tp = sum(1 for p in s6_prompts if p["should_abstain"] and p["did_abstain"])
    s6_fp = sum(1 for p in s6_prompts if (not p["should_abstain"]) and p["did_abstain"])
    s6_fn = sum(1 for p in s6_prompts if p["should_abstain"] and (not p["did_abstain"]))
    s6_tn = sum(1 for p in s6_prompts if (not p["should_abstain"]) and (not p["did_abstain"]))
    s6_cites = sum(len(p["citations"]) for p in s6_prompts)
    print(
        f"[S6] n={len(s6_prompts)} TP={s6_tp} FP={s6_fp} FN={s6_fn} TN={s6_tn} "
        f"cites={s6_cites} reported_cites="
        f"{s6_ai['citation_structural_summary']['evaluated_citations']}"
    )

    # 2. Reconcile Stage 11B.7 untouched
    s7_u = _load(S7 / "untouched_held_out_results.json")
    s7_ai = s7_u["ai_local_extractive_eval"]
    s7_prompts = s7_ai["prompts"]
    s7_tp = sum(1 for p in s7_prompts if p["should_abstain"] and p["did_abstain"])
    s7_fp = sum(1 for p in s7_prompts if (not p["should_abstain"]) and p["did_abstain"])
    s7_fn = sum(1 for p in s7_prompts if p["should_abstain"] and (not p["did_abstain"]))
    s7_tn = sum(1 for p in s7_prompts if (not p["should_abstain"]) and (not p["did_abstain"]))
    s7_cites = sum(len(p["citations"]) for p in s7_prompts)
    s7_sem = _load(S7 / "untouched_ai_semantic_review_single_author.json")
    s7_dep = s7_u["capability_aggregates"]["declared_dependencies_strict"]["micro"]
    print(
        f"[S7-untouched] n={len(s7_prompts)} TP={s7_tp} FP={s7_fp} FN={s7_fn} TN={s7_tn} "
        f"cites={s7_cites} dep_strict_micro={s7_dep} "
        f"sem_keys={list(s7_sem.keys())}"
    )

    # 3. Reconcile Stage 11B.8 B0-B3
    s8_u = _load(S8 / "untouched_comparative_results.json")
    all_diffs = 0
    for sname, sdata in s8_u["systems"].items():
        res = _recompute_s8_system(sname, sdata)
        all_diffs += len(res["diffs"])
        print(f"[S8] {sname}: diffs={res['diffs']} summary={res['recomputed']}")

    # 4. Separate citation vs atomic factual claim analysis for Stage 11B.8 B2
    s8_sem = _load(S8 / "untouched_semantic_review_single_author.json")
    b2_prompts = s8_u["systems"]["B2_stage11b8_full"]["prompts"]
    sem_by_id = {e["prompt_id"]: e for e in s8_sem["prompt_level_reviews"]}

    loc_total = 0
    struct_total = 0
    core_cites = 0
    tang_cites = 0
    unsup_fp_cites = 0
    struct_claims_by_prompt = 0
    for p in b2_prompts:
        cnt = _count_atomic_factual_claims(p["actual_answer"], p["did_abstain"])
        loc_total += cnt["location_claims"]
        struct_total += cnt["structural_fact_claims"]
        if cnt["structural_fact_claims"] > 0:
            struct_claims_by_prompt += 1
        for cr in sem_by_id[p["prompt_id"]]["citation_reviews"]:
            if cr["label"] == "CORE_SUPPORTING":
                core_cites += 1
            elif cr["label"] == "TANGENTIAL_CALLER_CONTEXT":
                tang_cites += 1
            elif cr["label"] == "FALSE_PREMISE_UNSUPPORTED":
                unsup_fp_cites += 1

    total_cites = core_cites + tang_cites + unsup_fp_cites
    total_atomic = loc_total + struct_total
    rc = s8_sem["prompt_rubric_counts"]
    print(
        f"[S8-B2-Citations] total={total_cites} core={core_cites} "
        f"({core_cites/total_cites:.4f}) tangential={tang_cites} "
        f"({tang_cites/total_cites:.4f}) false_premise={unsup_fp_cites} "
        f"({unsup_fp_cites/total_cites:.4f}) combined_non_core={tang_cites+unsup_fp_cites} "
        f"({(tang_cites+unsup_fp_cites)/total_cites:.4f})"
    )
    print(
        f"[S8-B2-AtomicClaims] location_claims={loc_total} "
        f"structural_fact_claims={struct_total} "
        f"(across {struct_claims_by_prompt} answered prompts) "
        f"total_atomic_claims={total_atomic} "
        f"false_premise_loc_claim_rate={unsup_fp_cites/total_atomic:.4f} "
        f"non_core_loc_plus_fp_over_atomic={(tang_cites+unsup_fp_cites)/total_atomic:.4f}"
    )
    print(
        f"[S8-B2-AnswerRates] fully_supported={rc['FULLY SUPPORTED']}/60 "
        f"({rc['FULLY SUPPORTED']/60:.4f}) "
        f"fully_over_answered={rc['FULLY SUPPORTED']}/39 ({rc['FULLY SUPPORTED']/39:.4f}) "
        f"partially_supported={rc['PARTIALLY SUPPORTED']}/60 "
        f"({rc['PARTIALLY SUPPORTED']/60:.4f}) "
        f"appropriate_abstention={rc['NOT APPLICABLE']}/20 ({rc['NOT APPLICABLE']/20:.4f})"
    )
    print(f"TOTAL_ARITHMETIC_DISCREPANCIES={all_diffs}")
    return 0 if all_diffs == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
