# 17 — Statistical Analysis Plan (Summary)

Full technical specification resides in [`docs/research/STAGE_11B_10_STATISTICAL_ANALYSIS_PLAN.md`](../../STAGE_11B_10_STATISTICAL_ANALYSIS_PLAN.md), implemented in `scripts/analyze_study_results.py`.

- **Clustering Rule:** Aggregate repeated tasks (`T1`–`T8`) to **one row per participant per condition** before any hypothesis test or CI (`n` = participants, NEVER task rows).
- **Primary Comparisons (A vs B):** Paired Wilcoxon signed-rank (`rank_biserial_r`) and paired t-test (`cohens_dz`), plus Cliff's delta and deterministic participant-level bootstrap 95% CI (`seed=20270101`).
- **Inter-Rater Agreement:** Unweighted Cohen's kappa (6 rubric categories) and quadratic-weighted Cohen's kappa (ordinal support `0/1/2`).
- **Zero Premature Claims:** No significance or productivity claims exist prior to real participant data collection.
