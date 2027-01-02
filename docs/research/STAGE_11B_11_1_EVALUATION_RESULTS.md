# Stage 11B.11.1 — Fresh Independent Generalization Evaluation Results (Phase I)

- **Date:** `2027-01-02`
- **Dataset:** `UNTOUCHED_REAL_WORLD_S11_1` ([`DATASET_REGISTRY_V7.json`](./DATASET_REGISTRY_V7.json))
- **Evaluation Script:** [`scripts/evaluate_stage_11b11_1.py`](../../scripts/evaluate_stage_11b11_1.py) (strictly static, zero target execution, `LOCAL_EXTRACTIVE` only, `₦0`)
- **Frozen `B5.2` Manifest:** [`B5_2_CONFIGURATION_MANIFEST.json`](./B5_2_CONFIGURATION_MANIFEST.json) (`SHA-256: 33c3506326332519326006d2faf8b18fd2f157dce249bcde98e4dfb1d2d8cc47`, `7/7` source hashes verified)
- **Prior Baselines Loaded Verbatim:** `B5` (`41f8b5c2ec7188da8ff55249af2efdb742072c85`), `B5.1` (`ece8f477967e6af8b037b1cbf3878bced3f801bb`)
- **Leakage Audit:** `clean=True` (`0` repo overlaps, `0` SHA overlaps with `v1`–`v6`, `50/50` unique prompts, `0` duplicates)

## 1. Fresh Repository Cohort (`5` Repos, `50` Unique Prompts)

| Repo | License | Language | Commit SHA | Entry Point | Runtime Deps | PEP 735 Groups |
|---|---|---|---|---|---:|---:|
| `pallets/markupsafe` | BSD-3-Clause | Python | `4e111271b1494995708a9e878a10829b5e10c7ba` | `src/markupsafe/__init__.py` | `0` | `7` |
| `pytest-dev/pluggy` | MIT | Python | `faab68002b57628829a7c29cfccd0c1bae0c43f2` | `src/pluggy/__init__.py` | `0` | `2` |
| `pytest-dev/iniconfig` | MIT | Python | `3ea727eafdc787a008a9ba5f481abd4623607941` | `src/iniconfig/__init__.py` | `0` | `1` |
| `expressjs/compression` | MIT | JavaScript | `8a2641d877875e652266840407346b6a1be6de13` | `index.js` | `8` | `0` |
| `developit/mitt` | MIT | TypeScript | `6b41670516ed8e8b738612f60491995470aa63b3` | `src/index.ts` | `0` | `0` |

> **Pre-Evaluation Crash Fix Disclosure:** Draft freeze `ea429893c9d416732ea0907e48544fcede0912a391824e467ce235f09fe4efc4` crashed with `AttributeError` in `entrypoint_analyzer.py:417` on list-form `[tool.setuptools].packages` (`pluggy`, `iniconfig`) before any Phase I numbers were produced. It was defensively patched, covered by a regression test, and re-frozen (`33c35063...`) prior to executing this single evaluation run.

## 2. Comparative Results (`B5` vs `B5.1` vs `B5.2`)

| Metric | `B5` (`41f8b5c`) | `B5.1` (`ece8f47`) | `B5.2` (Frozen) |
|---|---:|---:|---:|
| Core Abstention `TP/FP/FN/TN` (`n=40`) | `15/2/0/23` | `15/2/0/23` | `15/2/0/23` |
| Core Abstention Precision / Recall / F1 | `0.8824 / 1.0000 / 0.9375` | `0.8824 / 1.0000 / 0.9375` | `0.8824 / 1.0000 / 0.9375` |
| Answer Coverage (`sufficient / partial / wrongly abstained`, `n=25`) | `22 / 1 / 2` | `22 / 1 / 2` | `22 / 1 / 2` |
| False-Premise Rejection (`n=15`) | `15/15 (100%)` | `15/15 (100%)` | `15/15 (100%)` |
| `partial_evidence` (`partial / abstained / sufficient`, `n=5`) | `1 / 4 / 0` | `1 / 4 / 0` | `1 / 4 / 0` |
| `ambiguous` (`abstained / partial / sufficient`, `n=5`) | `0 / 1 / 4` | `0 / 1 / 4` | `0 / 1 / 4` |
| Structural Citation Validity | `87/87 (1.0000)` | `87/87 (1.0000)` | `87/87 (1.0000)` |
| Expected-File Citation Match | `49/87 (0.5632)` | `49/87 (0.5632)` | `49/87 (0.5632)` |
| Overlapping Redundant Citations | `0` | `0` | `0` |
| Citation Relevance (`CORE / TANGENTIAL / UNRELATED`) | `49 / 21 / 17` | `49 / 21 / 17` | `49 / 21 / 17` |
| Atomic Claim Records (`total / evaluated / not_eval / n/a`) | `143 / 119 / 3 / 21` | `143 / 119 / 3 / 21` | `143 / 119 / 3 / 21` |
| Deterministic Unsupported Claim Rate (`strict` / `primary` / `lenient`) | `0.0000 / 0.0000 / 1.0000*` | `0.0000 / 0.0000 / 1.0000*` | `0.0000 / 0.0000 / 1.0000*` |
| Provider Attribution Accuracy | `50/50 (1.0000)` | `50/50 (1.0000)` | `50/50 (1.0000)` |
| Cold Latency (`n=50`, median / p95 / max ms) | `182.53 / 1103.51 / 1371.21` | `184.74 / 1216.08 / 1384.53` | **`95.27 / 595.74 / 861.11`** |
| Warm Latency (`n=45`, median / p95 / max ms) | `N/A` | `N/A` | **`37.54 / 171.66 / 199.21`** |

`*` `lenient_partial_as_supported_rate = 1.0000` (`119/119` deterministically evaluated claims `FULLY_SUPPORTED`; `0` `PARTIALLY_SUPPORTED`; `3` prose assertions left `NOT_EVALUATED`; `0` human ratings in [`STAGE_11B_11_1_FRESH_CLAIM_REVIEW_WORKSHEET.csv`](./human_review/STAGE_11B_11_1_FRESH_CLAIM_REVIEW_WORKSHEET.csv)).

## 3. Entry-Point & Dependency Extraction (`B5.2`)

- **Entry Points:** **`Top-1 = 5/5 (100%)`**, **`Top-3 = 5/5 (100%)`**.
  - `markupsafe`: `src/markupsafe/__init__.py` (`LIBRARY_EXPORT`)
  - `pluggy`: `src/pluggy/__init__.py` (`LIBRARY_EXPORT`); `scripts/release.py` classified `DEVELOPMENT_SCRIPT` (deprioritized)
  - `iniconfig`: `src/iniconfig/__init__.py` (`LIBRARY_EXPORT`)
  - `compression`: `index.js` (`PROBABLE_APP`)
  - `mitt`: `src/index.ts` (`PROBABLE_APP`)
- **Runtime `DIRECT` Dependencies:** **`TP=8, FP=0, FN=0`** (`Precision=1.0000`, `Recall=1.0000`, `F1=1.0000`).
- **PEP 735 `[dependency-groups]`:** **`TP=21, FP=0, FN=1`** (`Precision=1.0000`, `Recall=0.9545`, `F1=0.9767`), **`0` promoted-to-`DIRECT` production violations**.

## 4. Honest Observed Failures & Limitations (Zero Post-Hoc Tuning)

1. **False Abstentions on Entry-Point Questions (`FP=2/25`):** `ms-04` (`pallets/markupsafe`) and `cp-04` (`expressjs/compression`) abstained (`INSUFFICIENT_EVIDENCE`) because their phrasing did not trigger metadata routing or exceeded evidence thresholds.
2. **Compound `partial_evidence` Over-Abstention (`4/5`):** Only `mt-06` returned `PARTIAL_EVIDENCE`; `ms-06`, `pg-06`, `ic-06`, and `cp-06` abstained entirely instead of answering the supported half and rejecting the absent technology.
3. **Ambiguous Query Handling (`0/5` abstained):** Subjective questions (`ms-07`, `ic-07`, `cp-07`, `mt-07`) returned `SUFFICIENT_EVIDENCE` (`pg-07` returned `PARTIAL_EVIDENCE`).
4. **PEP 735 Cross-Group Deduplication (`FN=1`):** On `markupsafe/pyproject.toml`, `pytest` appears in both `[dependency-groups].tests` and `[dependency-groups].typing`; current manifest deduplication retained only the first group (`tests`).
5. **Human Semantic Review Pending:** `3` extracted claims remain `NOT_EVALUATED`, and **zero** human rater judgments have been collected.

## 5. Evidence Bundle Checksums (`docs/research/evidence/stage-11b11-1-2027-01-02/SHA256SUMS.txt`)

- `c0805b1d813b86bac5f0606048322947fbc4f72911fd579e5d6d34d577135b6c  fresh_s11_1_atomic_claims.json`
- `b9823184d9a1d6c64211c40e80165db756885699b601c669ace3b5dba8772ce0  fresh_s11_1_evaluation_results.json`
- `7259d69514f27ed2656ec85a4d91d7f804d20f432b85d71a7d9d9eeafa3c5251  fresh_s11_1_ground_truth.json`
- `b8a49b6ba11ee1eb2686fe5256d52359dfcb8872a65170396428ecb922858281  fresh_s11_1_leakage_audit.json`
- `75a71fb0e8168700f6f92ba47c51d22030499112c0374adb36921fed5fd95beb  s11_reconciled_metrics.json`
