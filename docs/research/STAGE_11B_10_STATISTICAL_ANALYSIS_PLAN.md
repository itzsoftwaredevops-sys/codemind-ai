# Stage 11B.10 — Statistical Analysis Plan (Future Human Studies)

- **Implementation:** [`scripts/analyze_study_results.py`](../../scripts/analyze_study_results.py)
- **Unit Tests:** [`tests/unit/test_stage11b10_study_analysis.py`](../../tests/unit/test_stage11b10_study_analysis.py)
- **Status:** **`READY — NO REAL PARTICIPANT DATA COLLECTED`**

## 1. Clustering & Independence Rule

Repeated tasks (`T1`–`T8`) performed by the same participant are **NOT** independent observations. `analyze_csv()` aggregates task rows strictly to **one summary row per participant per condition (`A` vs `B`)** before computing any difference, test statistic, effect size, or confidence interval (`n = n_participants_clustered`).

## 2. Planned Outcome Measures & Paired Tests

| Measure | Aggregation per Participant / Condition | Paired Comparison & Effect Size |
| :--- | :--- | :--- |
| Completion rate | Mean(`completed`) across `T1`–`T8` | Paired diff (`A - B`), Cohen's `dz`, Wilcoxon `W+`/`W-`, rank-biserial `r`, Cliff's delta |
| Correctness rate | Mean(`correct` in `{0, 0.5, 1}`) | Paired diff, Cohen's `dz`, Wilcoxon `r`, Cliff's delta, bootstrap 95% CI |
| Median completion time | Median(`time_seconds`) | Time saved (`A - B`), paired diff, bootstrap 95% CI |
| Error count | Mean(`errors`) | Paired diff, Cohen's `dz`, Wilcoxon `r`, Cliff's delta |
| Usability (`SUS`) | 10-item odd `(x-1)`, even `(5-x)`, `× 2.5` (`0–100`) | Descriptive median/IQR + paired comparison if administered after both conditions |

Bootstrap 95% CIs resample **participants** (not tasks) deterministically (`seed=20270101`, `1000` resamples).

## 3. Inter-Rater Agreement (Blinded Semantic Evaluation)

- **Nominal (6 rubric categories):** Unweighted Cohen's kappa (`compute_cohens_kappa`), reporting `observed_agreement` and `expected_agreement`.
- **Ordinal support (`0=UNSUPPORTED/CONTRADICTED`, `1=PARTIALLY`, `2=FULLY`):** Quadratic-weighted Cohen's kappa (`compute_weighted_kappa_quadratic`).
- **Disagreements:** Preserved alongside adjudicated consensus; original ratings are never overwritten.

## 4. A Priori Sample-Size Framework (`estimate_sample_size_paired`)

Normal approximation (`two-sided alpha = 0.05`, `power = 0.80`) with `+2` finite-sample `t`-distribution buffer:
- Large paired effect (`dz = 0.80`): `n >= 15` participants.
- Medium paired effect (`dz = 0.50`): `n >= 34` participants.
- *Self-test data (`--self-test`) is strictly synthetic for verifying arithmetic and is **excluded** from all academic findings.*
