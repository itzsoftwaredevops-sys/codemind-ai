# Stage 11B.9 — Metric Reconciliation (Raw Evidence vs Targets)

- **Date:** `2027-01-01` · **Reconciliation Script:** [`scripts/reconcile_stage11b6_11b8_metrics.py`](../../scripts/reconcile_stage11b6_11b8_metrics.py)
- **Arithmetic Discrepancies vs Committed Raw JSON:** **`0`**

---

## 1. Cross-Stage Abstention & Citation Reconciliation (Raw Counts)

| Stage / Split | `n` Prompts | `TP / FP / FN / TN` | Emitted Citations | Source Bundle |
| :--- | :---: | :---: | :---: | :--- |
| Stage 11B.6 (`heldout` — now diagnostic) | `12` | `0 / 0 / 3 / 9` | `48` | `stage-11b6-2027-01-01/ai_citation_review.json` |
| Stage 11B.7 (`clsx`/`ms`/`microgrid` — now post-hoc) | `8` | `1 / 0 / 2 / 5` | `22` | `stage-11b7-2027-01-01/untouched_held_out_results.json` |
| Stage 11B.8 `B0` (`S8`, now consumed) | `60` | `5 / 1 / 15 / 39` | `216` (`16` red.) | `stage-11b8-2027-01-01/untouched_comparative_results.json` |
| Stage 11B.8 `B1` (`S8`, now consumed) | `60` | `15 / 1 / 5 / 39` | `105` (`11` red.) | `stage-11b8-2027-01-01/untouched_comparative_results.json` |
| Stage 11B.8 `B2` (`S8`, now consumed) | `60` | `19 / 2 / 1 / 38` | `57` (`0` red.) | `stage-11b8-2027-01-01/untouched_comparative_results.json` |
| Stage 11B.8 `B3` (`S8`, now consumed) | `60` | `17 / 1 / 3 / 39` | `87` (`7` red.) | `stage-11b8-2027-01-01/untouched_comparative_results.json` |

## 2. Committed `S8` Latency Reconciliation (Disclosing First-Run vs Committed Re-Run)

| System | Committed JSON Median (`ms`) | Committed JSON p95 (`ms`) | Committed JSON Mean (`ms`) |
| :--- | :---: | :---: | :---: |
| `B0_stage11b6_exact` | `41.52` | `63.58` | `42.98` |
| `B1_stage11b7_exact` | `45.96` | `87.65` | `49.26` |
| `B2_stage11b8_full` | `46.11` | `79.69` | `49.32` |
| `B3_simple_lexical_0.25` | `0.69` | `2.28` | `0.92` |

*Note: Stage 11B.8 Markdown prose cited the earlier pre-re-hash run (`B2` median `35.03 ms`, `p95 = 56.77 ms`). Both runs produced identical non-latency metrics.*

## 3. Stage 11B.8 `B2` Citation Rates vs Atomic Factual Claim Rates (Separate Denominators!)

Never substitute citation counts (`57`) for atomic factual claim counts (`149`):

| Metric Category | Numerator / Denominator | Rate | Notes |
| :--- | :---: | :---: | :--- |
| Core supporting citation rate | `48 / 57` citations | **`0.8421`** | Directly answers the question |
| Tangential caller-context citation rate | `8 / 57` citations | `0.1404` | Real caller/context lines, not primary definition |
| False-premise unsupported citation rate | `1 / 57` citations | `0.0175` | `S8-EB-08` (`EventsController` vs absent `Keycloak`/`JWT`) |
| Combined non-core citation rate (`tangential + FP`) | `9 / 57` citations | **`0.1579`** | **Exceeds `10%` if used as strict claim proxy** |
| Atomic location claims (1 per citation bullet) | `57` | — | Under `Most Relevant Code Locations:` |
| Atomic structural fact claims (deterministic) | `92` | — | Across `39` answered prompts (`Persisted Static Intelligence Summary:`) |
| Total atomic factual claims | `149` (`57 + 92`) | — | Denominator for atomic rates below |
| False-premise unsupported / total atomic claims | `1 / 149` | `0.0067` | Denominator includes `92` deterministic static facts |
| `(Tangential + FP)` / total atomic claims | `9 / 149` | `0.0604` | Denominator includes `92` deterministic static facts |
| Fully supported answer rate (all `60` prompts) | `29 / 60` | `0.4833` | Excludes `19` true abstentions from numerator |
| Fully supported answer rate (`39` answered prompts) | `29 / 39` | `0.7436` | `9` partially supported, `1` unsupported |
| Partially supported answer rate (`60` prompts) | `9 / 60` | `0.1500` | Includes `S8-IL-09`, `S8-IL-10`, `S8-TS-03`, etc. |
| Appropriate abstention rate (`20` unanswerable) | `19 / 20` | **`0.9500`** | `1` missed (`S8-EB-08`) |

## 4. Original Proposed Targets vs Stage 11B.8 Frozen Protocol Targets

| Target Dimension | Original Proposed Target | Stage 11B.8 Frozen Protocol Target | Measured `B2` (`S8`) | Original Target Met? |
| :--- | :---: | :---: | :---: | :--- |
| Abstention Recall | `>= 85%` | `>= 85%` | **`95.00%`** (`19/20`) | **MET** |
| Abstention Precision | `>= 85%` | `>= 85%` | **`90.48%`** (`19/21`) | **MET** |
| Answerable-question coverage | `>= 90%` | `>= 85%` *(softer)* | **`95.00%`** (`38/40`; strict `ans` `28/30 = 93.33%`) | **MET** |
| Unsupported factual claim rate | `<= 10%` | *(omitted from automated dict)* | `15.79%` (non-core cites `9/57`) / `1.75%` (FP-only `1/57`) / `6.04%` (`9/149` atomic) / `0.67%` (`1/149` atomic) | **DENOMINATOR-DEPENDENT** *(NOT met on strict non-core citation proxy!)* |
| Structural citation validity | `100%` | `100%` | **`100.00%`** (`57/57`) | **MET** |
| Provider attribution accuracy | `100%` | *(omitted from automated dict)* | **`100.00%`** (`60/60` `LOCAL_EXTRACTIVE`, `egress_used=False`) | **MET (recomputed)** |

*Historical protocols (`STAGE_11B_6_EVALUATION_PROTOCOL.md`, `STAGE_11B_8_RESEARCH_PROTOCOL.md`) were NOT modified.*
