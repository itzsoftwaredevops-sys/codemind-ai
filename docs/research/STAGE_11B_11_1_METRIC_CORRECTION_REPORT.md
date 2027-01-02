# Stage 11B.11.1 — Scientific Metric Correction & S11 Reconciliation Report

- **Date:** `2027-01-02`
- **Corrected Pipeline:** [`scripts/research_claim_evaluator.py`](../../scripts/research_claim_evaluator.py)
- **Reconciled Output:** [`docs/research/evidence/stage-11b11-1-2027-01-02/s11_reconciled_metrics.json`](./evidence/stage-11b11-1-2027-01-02/s11_reconciled_metrics.json)
- **Blank Human Worksheet:** [`docs/research/human_review/STAGE_11B_11_1_CLAIM_REVIEW_WORKSHEET.csv`](./human_review/STAGE_11B_11_1_CLAIM_REVIEW_WORKSHEET.csv) (`0` human ratings populated)
- **Historical Preservation:** Original [`docs/research/evidence/stage-11b11-2027-01-02/`](./evidence/stage-11b11-2027-01-02/) (`SHA256SUMS.txt`: `5c1e8f69e831dab8b93d30056ae5dbc0b64d55d66eb511c414f886b69573a247`) is preserved **byte-for-byte untouched**.

## 1. Identified Proxy-Metric Defect (`scripts/evaluate_stage_11b11.py`)

An independent methodology review identified that Stage 11B.11 equated structural citation validity with factual claim support across all three compared systems:
- **`B3`:** `atomic_claims_total = max(1, len(cites))`, `atomic_claims_supported = b3_valid` (unless `should_abstain and not did_abstain`).
- **`B4` (`~lines 624–633`):** `b4_claims_tot = len(b4_cites)`, `b4_claims_sup = b4_valid` (unless `should_abstain and not did_abstain and evidence_state == "SUFFICIENT_EVIDENCE"`).
- **`B5` (`~lines 719–728`):** `b5_claims_tot = len(b5_cites)`, `b5_claims_sup = b5_valid` (same rule).

**Why this was invalid:** One citation does not equal one factual claim; a valid path and line range establish only *structural citation validity*, **never** semantic entailment. Consequently, the previously reported Stage 11B.11 `0/166 (0.0000)` `B5` unsupported claim rate (and `25/265` for `B4`, `98/287` for `B3`) **must NOT be cited as independently verified semantic claim support**.

## 2. Corrected Ten-Metric Framework (`scripts/research_claim_evaluator.py`)

1. Structural citation validity (`valid_file_and_line_bounds`)
2. Expected-file citation matching
3. Citation relevance (`CORE_SUPPORTING`, `SUPPORTING_CONTEXT`, `TANGENTIAL`, `UNRELATED`)
4. Citation semantic support (`ENTAILS`, `PARTIAL`, `DOES_NOT_ENTAIL`, `NOT_EVALUATED`)
5. Atomic factual claim support (`FULLY_SUPPORTED`, `PARTIALLY_SUPPORTED`, `UNSUPPORTED`, `CONTRADICTED`, `UNVERIFIABLE`, `NOT_APPLICABLE`, `NOT_EVALUATED`)
6. Unsupported factual claim rate (`UNSUPPORTED / eligible_evaluated_claims`) with `strict` / `primary` / `lenient` sensitivity analysis for `PARTIALLY_SUPPORTED`
7. Contradicted factual claim rate (reported separately)
8. Unverifiable factual claim rate (reported separately)
9. Appropriate abstention
10. Answer completeness (`COMPLETE`, `PARTIAL`, `INCOMPLETE`, `ABSTAINED`)

## 3. Historical vs Corrected Stage 11B.11 (`B3` / `B4` / `B5`)

| Metric | `B3` Legacy | `B4` Verbatim | `B5` Frozen | Corrected Status |
|---|---:|---:|---:|---|
| Core Abstention `TP/FP/FN/TN` (`n=64`) | `7/0/17/40` | `9/0/15/40` | `24/0/0/40` | Valid binary count (preserved) |
| Structural Citation Validity | `287/287` | `265/265` | `166/166` | Valid structural metric |
| Expected-File Citation Matches | `58/287` | `78/265` | `95/166` | Distinct from semantic entailment |
| Overlapping Redundant Citations | `51` | `0` | `0` | Valid deterministic metric |
| *Legacy proxy* unsupported claim rate | `0.3415` (`98/287`) | `0.0943` (`25/265`) | `0.0000` (`0/166`) | **DEPRECATED PROXY — DO NOT CITE AS SEMANTIC** |
| Corrected Semantic Claim Support | `NOT_EVALUATED` | `NOT_EVALUATED` | `NOT_EVALUATED` | Raw `content` text was not persisted in S11 JSON |

## 4. Post-Hoc Breakdown of the `71` Non-Expected `B5` Citations (`166 - 95 = 71`)

Original `expected_files` labels were **never modified**. Post-hoc inspection shows the `71` remaining references are **not** all unrelated/unsupported:

| Post-Hoc Category | Count | Interpretation |
|---|---:|---|
| `POST_HOC_METADATA_SIBLING_FILE` | `23` | Metadata queries return up to 4 representative files; ground truth listed 1–2 primary files |
| `POST_HOC_OTHER_RELATED_OR_TANGENTIAL` | `17` | Neighboring files on generic-vocab/dependency queries |
| `POST_HOC_PARTIAL_RELATED_CONTEXT` | `11` | Related source files on compound partial queries |
| `POST_HOC_SINGLE_FILE_CALLER_OR_IMPORT` | `8` | Callers/importers around the requested target file |
| `POST_HOC_MULTI_FILE_NEIGHBOR` | `5` | Adjacent modules on multi-file queries |
| `POST_HOC_PACKAGE_REEXPORT_CONTEXT` | `3` | `__init__.py` re-export files |
| `POST_HOC_TEST_CONTEXT` | `3` | Relevant test references |
| `POST_HOC_MANIFEST_OR_LOCKFILE` | `1` | Manifest/lockfile companion |
| **Total** | **`71`** | **Do NOT assume all 71 are unsupported** |

> **Key Limitation:** Because `real_world_s11_evaluation_results.json` did not persist raw assistant `content` strings, true claim-level extraction on the original S11 run is marked **`NOT_EVALUATED`**. Phase I (`evaluate_stage_11b11_1.py`) persists full `response_text` and evaluates independent atomic factual claims directly.

