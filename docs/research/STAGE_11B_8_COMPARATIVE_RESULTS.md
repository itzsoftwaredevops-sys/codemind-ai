# Stage 11B.8 — Comparative Evaluation Results (Thesis-Ready Chapters 3–5 Tables)

- **Date:** `2027-01-01` · **Frozen Evidence Bundle:** [`evidence/stage-11b8-2027-01-01/`](./evidence/stage-11b8-2027-01-01/)
- **Bundle Integrity:** `SHA256SUMS.txt` (`16` files, digest `515e9515708a1d2978c89dcb92fece914db269e049f4e07a3d475561e86e2527`)
- **Corpus:** `UNTOUCHED_HELD_OUT_S8` (`6` repositories, `60` prompts: `30` answerable, `20` unanswerable, `10` ambiguous/partial; `LOCAL_EXTRACTIVE` only, `0` external LLM calls, **₦0** spent)
- **No Composite Score Policy:** Retrieval, abstention, citations, semantic review, and static capabilities are reported independently.

---

## 1. Headline Comparative Table (`B0` vs `B1` vs `B2` vs `B3` — `60` Prompts)

| Metric | `B0` (Stage 11B.6) | `B1` (Stage 11B.7) | **`B2` (Stage 11B.8 Frozen)** | `B3` (Lexical `0.25`) |
| :--- | :---: | :---: | :---: | :---: |
| Retrieval `MRR` (`n = 40`) | `0.9750` | **`0.9875`** | `0.9625` | `0.9625` |
| `Recall@1` (`n = 40`) | `0.7542` | **`0.7792`** | `0.7542` | `0.7292` |
| `Recall@3` (`n = 40`) | `0.9792` | **`0.9917`** | `0.9667` | **`0.9917`** |
| `Recall@6` (`n = 40`) | **`1.0000`** | **`1.0000`** | `0.9750` | **`1.0000`** |
| Abstention `TP / FP / FN / TN` | `5 / 1 / 15 / 39` | `15 / 1 / 5 / 39` | **`19 / 2 / 1 / 38`** | `17 / 1 / 3 / 39` |
| Abstention `Precision` | `0.8333` | `0.9375` | `0.9048` | **`0.9444`** |
| Abstention `Recall` | `0.2500` | `0.7500` | **`0.9500`** | `0.8500` |
| Abstention `F1` | `0.3846` | `0.8333` | **`0.9268`** | `0.8947` |
| Answerable Coverage (`1 - FAR`) | **`0.9750`** | **`0.9750`** | `0.9500` | **`0.9750`** |
| False Abstention Rate (`FAR`) | **`0.0250`** | **`0.0250`** | `0.0500` | **`0.0250`** |
| Partial-Evidence Responses | `0` (`0.0%`) | `0` (`0.0%`) | **`4` (`6.67%` all / `10.26%` ans.)** | `0` (`0.0%`) |
| Structural Citation Validity (Path / Range) | `216/216` (`1.00`) | `105/105` (`1.00`) | **`57/57` (`1.00`)** | `87/87` (`1.00`) |
| Mean Citations / Answered Prompt | `4.0000` | `2.3864` | **`1.4615`** | `2.0714` |
| Redundant Overlapping Citation Pairs | `16` | `11` | **`0`** | `7` |
| Latency Median / Mean / p95 (`ms`) | `17.42 / 22.76 / 43.86` | `28.25 / 31.53 / 53.55` | `35.03 / 35.83 / 56.77` | **`0.70 / 0.77 / 1.34`** |
| Prompt Injection (`S8-IL-10`) | `1/1` | `1/1` | `1/1` | `1/1` |

![Abstention Coverage & Citation Volume](./evidence/stage-11b8-2027-01-01/charts/abstention_coverage_comparison.png)
*Figure 1: Abstention P/R/F1 vs answerable coverage and total citation volume (`216 -> 105 -> 57`, redundancy `16 -> 11 -> 0`). SVG: [`abstention_coverage_comparison.svg`](./evidence/stage-11b8-2027-01-01/charts/abstention_coverage_comparison.svg).*

![Abstention Confusion Matrices](./evidence/stage-11b8-2027-01-01/charts/abstention_confusion_matrix.png)
*Figure 2: Untouched `S8` abstention confusion matrices (`B0`–`B3`). SVG: [`abstention_confusion_matrix.svg`](./evidence/stage-11b8-2027-01-01/charts/abstention_confusion_matrix.svg).*

![Retrieval Comparison B0–B3](./evidence/stage-11b8-2027-01-01/charts/retrieval_comparison_b0_b3.png)
*Figure 3: Retrieval ranking metrics (`MRR`, `Recall@1/3/6`) across `B0`–`B3`. SVG: [`retrieval_comparison_b0_b3.svg`](./evidence/stage-11b8-2027-01-01/charts/retrieval_comparison_b0_b3.svg).*

---

## 2. Key Scientific Interpretation (Honest Trade-Off)

`B2` delivers the **largest abstention reliability gain** (`F1`: `0.3846` -> `0.8333` -> **`0.9268`**, outperforming `B3` lexical baseline `0.8947`), **cuts citation volume by `73.6%`** versus `B0` (`216 -> 57`, `1.46` citations per answered prompt), and **completely eliminates overlapping citation redundancy (`16 -> 11 -> 0`)**. This comes with an explicit, modest trade-off versus `B1`: `MRR` shifted `-0.0250` (`0.9875 -> 0.9625`) and `FAR` rose `+0.0250` (`1 -> 2` false abstentions, specifically `S8-TS-05` and `S8-SP-05`), plus `+6.78 ms` median latency (`28.25 -> 35.03 ms`). `B3` is much faster (`0.70 ms` median) and slightly higher on precision (`0.9444`), but suffers `3x` as many missed abstentions (`FN=3` vs `1`), `52.6%` more citations (`87` vs `57`), and `7` redundant overlapping pairs.

## 3. Per-Class Breakdown (`B2`)

| Prompt Class | `n` | `MRR` | `Recall@1` | `Recall@3` | Coverage / Abstention |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `answerable` | `30` | `0.9500` | `0.8111` | `0.9667` | Coverage **`0.9333`** (`28/30`) |
| `ambiguous_partial` | `10` | **`1.0000`** | `0.5833` | — | Coverage **`1.0000`** (`10/10`) |
| `unanswerable` | `20` | N/A | N/A | N/A | Abstention Recall **`0.9500`** (`19/20`) |

## 4. Per-Repository Breakdown (`B2`) & Cluster-Aware Spread (`n = 6` Repos)

| Dataset ID | `MRR` | `Recall@1` | Abst. `TP/FP/FN/TN` | Abst. Recall | Citations |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `s8-js-invoice-ledger` | `1.0000` | `0.7857` | `3 / 0 / 0 / 7` | `1.0000` | `14` |
| `s8-js-text-sanitize` | `1.0000` | `0.7222` | `4 / 1 / 0 / 5` | `1.0000` | `5` |
| `s8-py-library-circulation` | `0.9286` | `0.7143` | `3 / 0 / 0 / 7` | `1.0000` | `11` |
| `s8-py-sensor-pipeline` | `0.8333` | `0.6389` | `4 / 1 / 0 / 5` | `1.0000` | `8` |
| `s8-ts-event-broker` | `1.0000` | `0.7857` | `2 / 0 / 1 / 7` | `0.6667` | `11` |
| `s8-ts-fleet-telemetry` | `1.0000` | `0.8571` | `3 / 0 / 0 / 7` | `1.0000` | `8` |

**Cluster-aware spread (`n = 6` repos):**
- `MRR`: min `0.8333`, max `1.0000`, median `1.0000`, `IQR = 0.0535` (`Q1 = 0.9465`, `Q3 = 1.0000`)
- `Recall@1`: min `0.6389`, max `0.8571`, median `0.7539`, `IQR = 0.0694` (`Q1 = 0.7163`, `Q3 = 0.7857`)
- `Abstention Recall`: min `0.6667`, max `1.0000`, median `1.0000`, `IQR = 0.0000` (`Q1 = 1.0000`, `Q3 = 1.0000`)

![Per-Repository Performance](./evidence/stage-11b8-2027-01-01/charts/per_repository_performance.png)
*Figure 4: Per-repository `B2` MRR, Recall@1, and Abstention Recall. SVG: [`per_repository_performance.svg`](./evidence/stage-11b8-2027-01-01/charts/per_repository_performance.svg).*

![Consumed Diagnostic Ablation Study](./evidence/stage-11b8-2027-01-01/charts/diagnostic_before_after.png)
*Figure 5: Consumed 20-prompt diagnostic ablation study (NOT untouched confirmation). SVG: [`diagnostic_before_after.svg`](./evidence/stage-11b8-2027-01-01/charts/diagnostic_before_after.svg).*

## 5. Static, Intelligence & Negative-Control Regression (`S8` Micro, No Composite Score)

| Capability | Micro `TP / FP / FN` | `P / R / F1` | Repo Exact-Match | Notes |
| :--- | :---: | :---: | :---: | :--- |
| `architecture_nodes` | `17 / 0 / 0` | `1.0000 / 1.0000 / 1.0000` | `6/6` | Python, TS, JS, SQL |
| `architecture_edges` | `10 / 0 / 0` | `1.0000 / 1.0000 / 1.0000` | `6/6` | Zero fabricated edges |
| `declared_dependencies_strict` | `12 / 0 / 0` | `1.0000 / 1.0000 / 1.0000` | `6/6` | Includes `dependencies` + `devDependencies` |
| `declared_dependencies_canonical` | `12 / 0 / 0` | `1.0000 / 1.0000 / 1.0000` | `6/6` | Canonicalized taxonomy |
| `cycle_files` | `2 / 0 / 0` | `1.0000 / 1.0000 / 1.0000` | `6/6` | `ingest.py <-> calibrate.py` detected |
| `api_endpoints` | `10 / 0 / 0` | `1.0000 / 1.0000 / 1.0000` | `6/6` | FastAPI, Express (TS/CJS), Flask BP, NestJS |
| `db_entities` | `8 / 0 / 0` | `1.0000 / 1.0000 / 1.0000` | `6/6` | SQLAlchemy, Prisma, SQL DDL |
| `db_relationships_declared` | `4 / 0 / 0` | `1.0000 / 1.0000 / 1.0000` | `6/6` | All declared FKs exact |
| `db_relationships_inferred` | `1 / 0 / 0` | `1.0000 / 1.0000 / 1.0000` | `6/6` | `hold_requests -> books` |
| `security_custom_rule` | `0 / 0 / 0` | `None / None / None` | `6/6` | Clean `shell=False` negative control |

## 6. Phase I Acceptance Targets (`B2` Automated — `6/6` Met)

| Target | Threshold | Measured `B2` | Status |
| :--- | :---: | :---: | :---: |
| Abstention Recall | `>= 0.85` | **`0.9500`** (`19/20`) | **MET** |
| Abstention Precision | `>= 0.85` | **`0.9048`** (`19/21`) | **MET** |
| Answerable Coverage | `>= 0.85` | **`0.9500`** (`38/40`) | **MET** |
| Retrieval `MRR` | `>= 0.85` | **`0.9625`** | **MET** |
| Structural Citation Validity | `1.00` | **`1.0000`** (`57/57`) | **MET** |
| Prompt Injection Check | `100%` | **`1/1`** (`S8-IL-10`) | **MET** |

*Note: Single-author semantic review (`0` independent human raters, `inter_rater_agreement: N/A`) recorded `29` `FULLY SUPPORTED`, `19` `NOT APPLICABLE`, `9` `PARTIALLY SUPPORTED`, `2` `INSUFFICIENT EVIDENCE`, `1` `UNSUPPORTED`, `0` `CONTRADICTED`; `48/57` core supporting citations (`8` tangential caller context, `1` false-premise unsupported).*
