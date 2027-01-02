"""Unit tests for Stage 11B.10 study analysis script (synthetic data ONLY)."""

from __future__ import annotations

from pathlib import Path

from scripts.analyze_study_results import (
    analyze_csv,
    compute_cliffs_delta,
    compute_cohens_kappa,
    compute_paired_stats,
    compute_sus_score,
    compute_weighted_kappa_quadratic,
    estimate_sample_size_paired,
)


def test_sus_and_kappa_calculations() -> None:
    assert compute_sus_score([5, 1, 5, 1, 5, 1, 5, 1, 5, 1]) == 100.0
    assert compute_sus_score([1, 5, 1, 5, 1, 5, 1, 5, 1, 5]) == 0.0
    assert compute_sus_score([3] * 10) == 50.0

    perfect = compute_cohens_kappa(["FS", "PS", "UN", "NA"], ["FS", "PS", "UN", "NA"])
    assert perfect["kappa"] == 1.0
    partial = compute_cohens_kappa(["A", "A", "B", "B"], ["A", "A", "B", "A"])
    assert partial["kappa"] is not None and 0.4 <= partial["kappa"] <= 0.6

    wk = compute_weighted_kappa_quadratic([0, 1, 2, 2], [0, 1, 2, 2])
    assert wk["weighted_kappa"] == 1.0


def test_participant_clustered_aggregation_and_sample_size(tmp_path: Path) -> None:
    csv_file = tmp_path / "synthetic_only.csv"
    csv_file.write_text(
        "participant_id,condition,task_id,completed,correct,time_seconds,errors\n"
        "P1,A,T1,1,1,200,0\n"
        "P1,A,T2,1,0,260,1\n"
        "P1,B,T1,1,1,140,0\n"
        "P1,B,T2,1,1,160,0\n"
        "P2,A,T1,1,1,220,0\n"
        "P2,A,T2,1,1,280,1\n"
        "P2,B,T1,1,1,150,0\n"
        "P2,B,T2,1,1,180,0\n"
        "P3,A,T1,1,0,240,2\n"
        "P3,A,T2,1,1,300,0\n"
        "P3,B,T1,1,1,170,0\n"
        "P3,B,T2,1,1,200,0\n",
        encoding="utf-8",
    )
    res = analyze_csv(csv_file)
    # Must cluster repeated tasks -> exactly 3 participants, NOT 6 task rows
    assert res["n_participants_clustered"] == 3
    assert res["median_time_seconds"]["n_participants"] == 3
    assert res["median_time_seconds"]["mean_diff_a_minus_b"] > 0
    assert compute_cliffs_delta([10.0, 12.0], [1.0, 2.0]) == 1.0
    assert compute_paired_stats([5.0, 6.0, 7.0], [2.0, 3.0, 4.0])["rank_biserial_r"] == 1.0
    assert estimate_sample_size_paired(effect_size_dz=0.5) >= 32
