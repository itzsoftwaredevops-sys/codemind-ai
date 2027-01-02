"""Reproducible participant-clustered statistical analysis toolkit for CODEMIND AI FYP studies.

Supports future real participant study data ONLY (NO hypothetical findings claimed):
  - Participant-level aggregation (NEVER treats repeated tasks from one participant
    as independent observations)
  - Task completion rate, correctness, median completion time, time saved, error rate
  - System Usability Scale (SUS) scoring (0–100)
  - Paired condition comparisons (Wilcoxon signed-rank normal approx + paired t-test)
  - Effect sizes (Cohen's dz, matched-pairs rank-biserial r, Cliff's delta)
  - Bootstrap 95% confidence intervals (deterministic seed)
  - Inter-rater agreement: unweighted & quadratic-weighted Cohen's kappa
  - A priori sample-size / power estimation (paired t-test normal approximation)

Run `--self-test` to validate arithmetic using clearly labeled SYNTHETIC fixture data
that MUST be excluded from academic findings.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
import statistics
import sys
from pathlib import Path
from typing import Any


def compute_sus_score(responses_1_to_5: list[int]) -> float:
    """Compute standard 10-item System Usability Scale (SUS) score in [0, 100]."""
    if len(responses_1_to_5) != 10:
        raise ValueError("SUS requires exactly 10 integer responses in 1..5.")
    total = 0
    for idx, val in enumerate(responses_1_to_5, start=1):
        if val < 1 or val > 5:
            raise ValueError(f"SUS item {idx} out of range 1..5: {val}")
        total += (val - 1) if (idx % 2 == 1) else (5 - val)
    return round(total * 2.5, 2)


def compute_cohens_kappa(
    rater_a: list[str],
    rater_b: list[str],
) -> dict[str, Any]:
    """Compute unweighted Cohen's kappa for paired nominal ratings."""
    if len(rater_a) != len(rater_b) or not rater_a:
        raise ValueError("Rater lists must be non-empty and equal length.")
    n = len(rater_a)
    cats = sorted(set(rater_a) | set(rater_b))
    p_o = sum(1 for a, b in zip(rater_a, rater_b, strict=True) if a == b) / n
    p_e = sum(
        (rater_a.count(c) / n) * (rater_b.count(c) / n)
        for c in cats
    )
    if math.isclose(1.0 - p_e, 0.0):
        return {"kappa": None, "observed_agreement": round(p_o, 4), "expected_agreement": 1.0}
    kappa = (p_o - p_e) / (1.0 - p_e)
    return {
        "kappa": round(kappa, 4),
        "observed_agreement": round(p_o, 4),
        "expected_agreement": round(p_e, 4),
        "n_items": n,
    }


def compute_weighted_kappa_quadratic(
    rater_a: list[int],
    rater_b: list[int],
    *,
    num_categories: int | None = None,
) -> dict[str, Any]:
    """Compute quadratic-weighted Cohen's kappa for ordinal integer ratings."""
    if len(rater_a) != len(rater_b) or not rater_a:
        raise ValueError("Rater lists must be non-empty and equal length.")
    min_c = min(min(rater_a), min(rater_b))
    max_c = max(max(rater_a), max(rater_b))
    k = num_categories if num_categories is not None else (max_c - min_c + 1)
    if k <= 1:
        return {"weighted_kappa": None, "n_items": len(rater_a)}
    n = len(rater_a)
    obs = [[0] * k for _ in range(k)]
    row_tot = [0] * k
    col_tot = [0] * k
    for a, b in zip(rater_a, rater_b, strict=True):
        ia, ib = a - min_c, b - min_c
        obs[ia][ib] += 1
        row_tot[ia] += 1
        col_tot[ib] += 1
    num = 0.0
    den = 0.0
    denom_sq = float((k - 1) ** 2)
    for i in range(k):
        for j in range(k):
            w = ((i - j) ** 2) / denom_sq
            num += w * (obs[i][j] / n)
            den += w * ((row_tot[i] / n) * (col_tot[j] / n))
    if math.isclose(den, 0.0):
        return {"weighted_kappa": None, "n_items": n}
    return {"weighted_kappa": round(1.0 - (num / den), 4), "n_items": n}


def compute_cliffs_delta(group_a: list[float], group_b: list[float]) -> float:
    """Compute non-parametric Cliff's delta (group_a vs group_b) in [-1, 1]."""
    if not group_a or not group_b:
        return 0.0
    gt = sum(1 for a in group_a for b in group_b if a > b)
    lt = sum(1 for a in group_a for b in group_b if a < b)
    return round((gt - lt) / (len(group_a) * len(group_b)), 4)


def compute_paired_stats(cond_a: list[float], cond_b: list[float]) -> dict[str, Any]:
    """Compute paired participant-level summary, Cohen's dz, rank-biserial r, and bootstrap CI."""
    if len(cond_a) != len(cond_b) or len(cond_a) < 2:
        raise ValueError("Need at least 2 paired participant observations.")
    n = len(cond_a)
    diffs = [a - b for a, b in zip(cond_a, cond_b, strict=True)]
    mean_d = statistics.mean(diffs)
    sd_d = statistics.stdev(diffs)
    dz = round(mean_d / sd_d, 4) if sd_d > 0 else None
    t_stat = round(mean_d / (sd_d / math.sqrt(n)), 4) if sd_d > 0 else None

    # Matched-pairs Wilcoxon signed-rank W+ / W- & rank-biserial r
    nz = [d for d in diffs if d != 0]
    if nz:
        ranked = sorted(enumerate(nz), key=lambda x: abs(x[1]))
        w_pos = 0.0
        w_neg = 0.0
        i = 0
        while i < len(ranked):
            j = i
            while j + 1 < len(ranked) and abs(ranked[j + 1][1]) == abs(ranked[i][1]):
                j += 1
            avg_rank = (i + j) / 2.0 + 1.0
            for k in range(i, j + 1):
                if ranked[k][1] > 0:
                    w_pos += avg_rank
                else:
                    w_neg += avg_rank
            i = j + 1
        w_total = w_pos + w_neg
        r_rb = round((w_pos - w_neg) / w_total, 4) if w_total > 0 else 0.0
    else:
        w_pos = w_neg = 0.0
        r_rb = 0.0

    # Deterministic bootstrap 95% CI on mean difference (paired resampling of participants)
    rng = random.Random(20270101)  # noqa: S311
    boots = sorted(
        statistics.mean(rng.choice(diffs) for _ in range(n))
        for _ in range(1000)
    )
    ci_low = round(boots[25], 4)
    ci_high = round(boots[974], 4)

    return {
        "n_participants": n,
        "median_a": round(statistics.median(cond_a), 4),
        "median_b": round(statistics.median(cond_b), 4),
        "mean_diff_a_minus_b": round(mean_d, 4),
        "sd_diff": round(sd_d, 4),
        "t_stat": t_stat,
        "cohens_dz": dz,
        "wilcoxon_w_plus": round(w_pos, 2),
        "wilcoxon_w_minus": round(w_neg, 2),
        "rank_biserial_r": r_rb,
        "cliffs_delta": compute_cliffs_delta(cond_a, cond_b),
        "bootstrap_95ci_mean_diff": [ci_low, ci_high],
    }


def estimate_sample_size_paired(
    *,
    effect_size_dz: float,
    alpha: float = 0.05,
    power: float = 0.80,
) -> int:
    """A priori paired sample-size estimate (normal approximation, two-sided alpha)."""
    if effect_size_dz <= 0:
        raise ValueError("effect_size_dz must be positive.")
    z_alpha = 1.96 if math.isclose(alpha, 0.05) else 2.576
    z_beta = 0.8416 if math.isclose(power, 0.80) else 1.2816
    n_approx = ((z_alpha + z_beta) / effect_size_dz) ** 2
    return int(math.ceil(n_approx)) + 2  # +2 finite-sample t-distribution buffer


def analyze_csv(csv_path: Path) -> dict[str, Any]:
    """Aggregate repeated task rows to participant level before computing paired statistics.

    Expected columns: participant_id,condition,task_id,completed,correct,time_seconds,errors
    condition values: A (baseline IDE) or B (CODEMIND B4).
    """
    by_participant: dict[str, dict[str, list[dict[str, float]]]] = {}
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            pid = row["participant_id"].strip()
            cond = row["condition"].strip().upper()
            by_participant.setdefault(pid, {"A": [], "B": []})[cond].append(
                {
                    "completed": float(row["completed"]),
                    "correct": float(row["correct"]),
                    "time_seconds": float(row["time_seconds"]),
                    "errors": float(row["errors"]),
                }
            )
    paired_pids = sorted(
        pid for pid, d in by_participant.items() if d["A"] and d["B"]
    )
    if len(paired_pids) < 2:
        raise ValueError("Need at least 2 participants with both A and B condition tasks.")

    def _agg(cond: str, key: str, fn: Any) -> list[float]:
        return [float(fn(r[key] for r in by_participant[pid][cond])) for pid in paired_pids]

    return {
        "n_participants_clustered": len(paired_pids),
        "completion_rate": compute_paired_stats(
            _agg("A", "completed", statistics.mean), _agg("B", "completed", statistics.mean)
        ),
        "correctness_rate": compute_paired_stats(
            _agg("A", "correct", statistics.mean), _agg("B", "correct", statistics.mean)
        ),
        "median_time_seconds": compute_paired_stats(
            _agg("A", "time_seconds", statistics.median),
            _agg("B", "time_seconds", statistics.median),
        ),
        "error_count_mean": compute_paired_stats(
            _agg("A", "errors", statistics.mean), _agg("B", "errors", statistics.mean)
        ),
    }


def _run_self_test() -> int:
    # SYNTHETIC DATA ONLY — strictly for verifying script arithmetic, NEVER academic evidence!
    sus = compute_sus_score([5, 1, 5, 1, 5, 1, 5, 1, 5, 1])
    assert sus == 100.0
    k = compute_cohens_kappa(["A", "A", "B", "B"], ["A", "A", "B", "A"])
    wk = compute_weighted_kappa_quadratic([0, 1, 2, 2], [0, 1, 1, 2])
    n_med = estimate_sample_size_paired(effect_size_dz=0.5)
    n_lrg = estimate_sample_size_paired(effect_size_dz=0.8)
    syn_a = [240.0, 310.0, 275.0, 290.0, 260.0, 305.0]
    syn_b = [180.0, 240.0, 210.0, 230.0, 195.0, 250.0]
    paired = compute_paired_stats(syn_a, syn_b)
    print(
        json.dumps(
            {
                "SELF_TEST_ONLY_SYNTHETIC_DATA": True,
                "excluded_from_academic_findings": True,
                "sus_perfect_check": sus,
                "kappa_check": k,
                "weighted_kappa_check": wk,
                "sample_size_dz_0_5": n_med,
                "sample_size_dz_0_8": n_lrg,
                "synthetic_paired_check": paired,
            },
            indent=2,
        )
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze CODEMIND AI participant study results.")
    parser.add_argument("--input-csv", type=Path, help="Path to anonymized participant CSV.")
    parser.add_argument("--self-test", action="store_true", help="Run synthetic arithmetic check.")
    args = parser.parse_args()
    if args.self_test:
        return _run_self_test()
    if not args.input_csv:
        parser.error("Provide --input-csv or --self-test.")
    print(json.dumps(analyze_csv(args.input_csv), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
