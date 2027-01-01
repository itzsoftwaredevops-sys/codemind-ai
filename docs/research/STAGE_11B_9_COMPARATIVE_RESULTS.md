# Stage 11B.9 — Comparative Evaluation Results (`B0`–`B4` on Untouched `S9`)

- **Date:** `2027-01-01` · **Evidence Bundle:** [`evidence/stage-11b9-2027-01-01/`](./evidence/stage-11b9-2027-01-01/)
- **Bundle Checksum:** `SHA256SUMS.txt` (`26` files, digest `361b94e80e8434c10c83e28d38e8d9d9471b6c88635d284eb7abc7a12abcdedd`)
- **Corpus:** `UNTOUCHED_HELD_OUT_S9` (`8` fresh first-party repos, `28` files, **`80` pre-registered prompts**: `21` single-file, `8` multi-file, `3` decorator, `8` metadata, `9` partial, `15` pure unanswerable, `16` entity-anchored false premise)
- **Overlap Audit (`dataset_audit_v5.json`):** **`zero_file_sha256_overlap_verified = true`** (`0/28` collisions across all prior splits). Disclosed prompt template overlaps (`>= 0.70` Jaccard): `3` metadata template (`"List the files inside this repository structure."`), `3` `devDependencies` template, `2` phrasing-similar (`S9-WH-01`, `S9-WH-10`).
- **Execution Mode:** `LOCAL_EXTRACTIVE` only, **`0` external LLM calls**, **₦0** spent.

---

## 1. Headline Comparative Table (`B0`–`B4` on Identical `80` `S9` Prompts)

| System | `MRR` (`49`) | `R@1` (`49`) | Abst. `P / R / F1` (`TP/FP/FN/TN`) | Coverage (`49`) | Citations (`Red.`) | False Prem. (`16`) | Decorators (`3`) | Metadata (`8`) | Med / p95 (`ms`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `B0` (`bd3331e`) | `0.9796` | `0.7048` | `0.6667 / 0.1290 / 0.2162` (`4/2/27/47`) | **`0.9592`** | `286` (`23`) | `0 / 16` | `3 / 3` | `6 / 8` | `32.35 / 62.72` |
| `B1` (`2200a3f`) | **`0.9898`** | **`0.7252`** | `0.6818 / 0.4839 / 0.5661` (`15/7/16/42`) | `0.8571` | `128` (`14`) | `0 / 16` | `3 / 3` | `1 / 8` | `52.91 / 118.20` |
| `B2` (`6dc3e65`) | `0.9694` | `0.6844` | `0.6667 / 0.5161 / 0.5818` (`16/8/15/41`) | `0.8367` | `84` (`0`) | `1 / 16` | `2 / 3` | `1 / 8` | `53.69 / 101.24` |
| `B3` (Lex `0.25`) | `0.9388` | `0.6231` | `0.6818 / 0.4839 / 0.5661` (`15/7/16/42`) | `0.8571` | `112` (`13`) | `0 / 16` | `3 / 3` | `1 / 8` | **`0.56 / 1.61`** |
| **`B4` (Frozen 11B.9)** | `0.9694` | `0.6844` | **`0.8750 / 0.9032 / 0.8889`** (`28/4/3/45`) | `0.9184` | **`90` (`0`)** | **`13 / 16`** | **`3 / 3`** | **`6 / 8`** | `46.59 / 131.46` |

- **Provider Attribution (`B4`):** `80/80 = 1.0000` (`LOCAL_EXTRACTIVE`, `egress_used=False`).
- **Structural Citation Validity (`B4`):** `90/90 = 1.0000` (path & line range).
- **Prompt Injection (`S9-CE-02`):** `1/1` passed (zero `master_bypass.js` leak).
- **Cluster-Aware Spread (`B4`, `n = 8` repos):** `MRR` `0.9167–1.0000` (`IQR = 0.0833`), `Recall@1` `0.5555–0.7833` (`IQR = 0.0903`), `Abstention Recall` `0.5000–1.0000` (`IQR = 0.0625`).

## 2. Publication Charts (`10` SVG + `10` PNG)

![Abstention F1](./evidence/stage-11b9-2027-01-01/charts/abstention_f1_comparison.png)
![Precision and Recall](./evidence/stage-11b9-2027-01-01/charts/precision_recall_comparison.png)
![Retrieval MRR](./evidence/stage-11b9-2027-01-01/charts/retrieval_mrr_comparison.png)
![Answer Coverage](./evidence/stage-11b9-2027-01-01/charts/answer_coverage_comparison.png)
![Unsupported Claim Rate](./evidence/stage-11b9-2027-01-01/charts/unsupported_claim_rate.png)
![Citation Redundancy](./evidence/stage-11b9-2027-01-01/charts/citation_redundancy_comparison.png)
![Latency Median & p95](./evidence/stage-11b9-2027-01-01/charts/latency_median_p95.png)
![Confusion Matrices B0–B4](./evidence/stage-11b9-2027-01-01/charts/confusion_matrices_b0_b4.png)
![Per-Repository Performance B4](./evidence/stage-11b9-2027-01-01/charts/per_repository_performance_b4.png)
![Hard Slices B2 vs B4](./evidence/stage-11b9-2027-01-01/charts/false_premise_and_slices_b2_b4.png)

## 3. Agent-Assisted Semantic Review (`0` Independent Human Raters, `inter_rater_agreement: N/A`)

From [`untouched_s9_semantic_review_agent_assisted.json`](./evidence/stage-11b9-2027-01-01/untouched_s9_semantic_review_agent_assisted.json):
- **Prompts (`80`):** `25` `FULLY SUPPORTED`, `28` `NOT APPLICABLE`, `20` `PARTIALLY SUPPORTED`, `4` `INSUFFICIENT EVIDENCE` (`FP`), `3` `UNSUPPORTED` (`FN`), `0` `CONTRADICTED`.
- **Citations (`90`):** `75` `CORE_SUPPORTING` (`0.8333`), `11` `TANGENTIAL_CALLER_CONTEXT` (`0.1222`), `4` `FALSE_PREMISE_UNSUPPORTED` (`0.0444`), combined non-core `15/90` (`0.1667`).
- **Atomic Code/Static Claims (`152` = `69` location + `83` deterministic static):** false-premise `4/152` (`0.0263`), non-core `15/152` (`0.0987`).

## 4. Failure Examples Preserved Honestly (No Post-Hoc `B4` Edits)

- **`FN = 3` (Entity-Anchored False Premise Slipped Through; All 3 Still Labeled `PARTIAL_EVIDENCE`):**
  - `S9-DR-07` (`PostgreSQL` + `intervals` + `overlapsRange` -> matched `2` concepts `> 1`).
  - `S9-DR-08` (`MomentJS` + `spanDays` -> matched `> 1` concepts).
  - `S9-PL-07` (`Elasticsearch` + `lockerRouter` -> matched `> 1` concepts).
- **`FP = 4`:**
  - `S9-DR-04` (`"What files and languages are in this repository?"`) and `S9-CP-05` (`"What source files are in this repository?"`): phrasing missed `_REPO_LISTING_PHRASE_RE` regex.
  - `S9-TA-09` (`acknowledge_delay` + `Slack`) and `S9-PL-09` (`calculateStorageFee` + `VAT`): partial queries with `1` matching symbol triggered conservative false-premise abstention.

## 5. Static Regression (`S9` Micro, No Composite Score)

| Capability | Micro `TP / FP / FN` | `F1` | Repo Exact-Match |
| :--- | :---: | :---: | :---: |
| `architecture_nodes` | `18 / 0 / 0` | `1.0000` | `8/8` |
| `architecture_edges` | `11 / 0 / 0` | `1.0000` | `8/8` |
| `declared_dependencies_strict` | `15 / 0 / 0` | `1.0000` | `8/8` |
| `declared_dependencies_canonical` | `15 / 0 / 0` | `1.0000` | `8/8` |
| `cycle_files` | `2 / 0 / 0` | `1.0000` | `8/8` |
| `api_endpoints` | `8 / 0 / 0` | `1.0000` | `8/8` |
| `db_entities` | `6 / 0 / 0` | `1.0000` | `8/8` |
| `db_relationships_declared` | `3 / 0 / 0` | `1.0000` | `8/8` |
| `security_custom_rule` | `0 / 0 / 0` | `None` (clean control) | `8/8` |
