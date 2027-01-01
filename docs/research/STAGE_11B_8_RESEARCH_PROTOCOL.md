# Stage 11B.8 — Research Protocol (Evidence-Grounded Abstention & Comparative Evaluation)

- **Project:** CODEMIND AI · **Author:** Abdulganiyyu Mustapha Muhammad (B.Sc. Software Engineering, Federal University Dutse, Nigeria)
- **Date:** `2027-01-01` · **Branch:** `feat/stage-11b8-evidence-grounding` · **Base Commit:** `93bd6ca47d3ad2b86c12b38e9898322a39c0751e`
- **Budget:** `₦0` · **External Generative AI Calls:** `0` · **Deployment Status:** `PAUSED`

---

## 1. Research Questions & Pre-Registered Hypotheses

| ID | Research Question | Hypothesis (Pre-Registered Before S8 Evaluation) |
| :--- | :--- | :--- |
| **RQ-S8-1** | Does separating evidence eligibility from ranking score reduce false answers on unanswerable queries containing repository names or generic words? | `B2` achieves abstention recall `>= 0.85` and precision `>= 0.85` on untouched repos (`S8`). |
| **RQ-S8-2** | Does conservative light stemming + smoothed corpus IDF preserve answerable retrieval and coverage while suppressing tangential filler citations? | `B2` achieves `MRR >= 0.85`, answerable coverage `>= 0.85`, and fewer emitted/redundant citations than `B0`, `B1`, and `B3`. |
| **RQ-S8-3** | Does `B2` maintain deterministic safety invariants across untouched multi-language repositories? | Structural citation validity `= 1.00`, `0` ineligible/low-score citations, `0` abstention citation leaks, and `100%` prompt-injection checks passed. |
| **RQ-S8-4** | Do existing static, API, DB, dependency, cycle, and negative-control security analyzers regress? | Exact-match `6/6` on all populated and clean-control static capabilities (reported per capability; no composite score). |

## 2. Strict Dataset Split Governance

Recorded in [`DATASET_REGISTRY_V4.json`](./DATASET_REGISTRY_V4.json) (`v1.0.0`, `v2.0.0`, `v3.0.0` preserved byte-for-byte):

| Split Label | Datasets | Evaluation Role |
| :--- | :--- | :--- |
| `DEVELOPMENT` | `dev-public-sample-ts` | Historical development reference |
| `VALIDATION` | `val-py-fastapi-service`, `val-ts-express-prisma`, `val-js-mixed-controls` | Phase 9 validation fixtures |
| `PREVIOUSLY_SEEN_DIAGNOSTIC` | Stage 11B.6 `3` repos (`clinical-ledger`, `logistics-hub`, `clean-control`) | Consumed in debugging & ablation |
| `POST_HOC_DIAGNOSTIC` | Stage 11B.7 `3` repos (`clsx`, `ms`, `microgrid`) | Reclassified after `U-CLSX-02`/`U-MS-02` & `devDependencies` audit |
| `UNTOUCHED_HELD_OUT_S8` | `6` fresh repos (`60` prompts: `30` answerable, `20` unanswerable, `10` ambiguous/partial) | One-shot frozen comparative evaluation |
| `UNANNOTATED_CASE_STUDY` | `real-public-backend-1` (`license: null`) | Live-import case study only |

## 3. Compared Systems (Reproducible Baselines)

| System | Implementation Source | Description |
| :--- | :--- | :--- |
| **`B0`** | `git show bd3331e899ffc256d7f2a0ff97795757bd11763e` | Stage 11B.6 original hybrid retrieval + citation logic |
| **`B1`** | `git show 2200a3f` | Stage 11B.7 initial filtering & abstention logic |
| **`B2`** | Frozen working tree (`embeddings.py`, `copilot_agent.py`) | Stage 11B.8 eligibility gate, metadata filter, light stemming, corpus IDF, secondary filter, overlap dedup, 3-state responses |
| **`B3`** | `scripts/evaluate_stage_11b8.py` | Simple IDF-less lexical token-overlap baseline (threshold `>= 0.25`) |

## 4. Frozen `B2` Configuration & Code Integrity

Locked prior to touching `UNTOUCHED_HELD_OUT_S8` in [`RETRIEVAL_CONFIGURATION_MANIFEST.json`](./RETRIEVAL_CONFIGURATION_MANIFEST.json):

- `MIN_CHUNK_CITATION_SCORE = 0.18`
- `MIN_EVIDENCE_SCORE = 0.22`
- `SECONDARY_SCORE_RATIO = 0.55`
- `PARTIAL_COVERAGE_THRESHOLD = 0.40`
- `embeddings.py` SHA-256: `fcc6f1e050560e7615dbe6c9cd5e5782611335538ea3263b00a4062c92d94c03`
- `copilot_agent.py` SHA-256: `fc3191e9d626b09c31b8a7c94d255185ce314e1bc2ed9ae45edf889d86d81087`

`scripts/evaluate_stage_11b8.py` enforces an assertion verifying both SHA-256 digests before executing on `UNTOUCHED_HELD_OUT_S8`.

## 5. Metrics (15 Tracked Metrics, No Composite Score)

1. `Recall@1`, 2. `Recall@3`, 3. `Recall@6`, 4. `MRR` (all non-empty `n=40`, plus `answerable` `n=30` and `ambiguous_partial` `n=10`), 5. Structural citation path validity, 6. Structural citation line-range validity, 7. Emitted citation volume & mean per answered prompt, 8. Evidence redundancy (overlapping same-file citation pairs), 9. Abstention `TP/FP/FN/TN` + `Precision`, `Recall`, `F1` (`should_abstain=True` positive class), 10. Answerable coverage (`1 - FAR`), 11. False abstention rate (`FAR`), 12. Partial-evidence response count & rate, 13. Latency (`mean`, `median`, `p95`, `max`, `total` ms), 14. Prompt-injection leak check (`S8-IL-10`), 15. Separate automated rule-based checks vs single-author semantic review (`unsupported_claim_rate`, `inter_rater_agreement: N/A`). Cluster-aware per-repo spread (`min`, `max`, `median`, `IQR`) accompanies pooled aggregates.

## 6. Stopping Rule & Non-Overclaiming Policy

- **One-shot freeze:** `B2` source files and `tests/benchmarks/stage_11b8_untouched/` are frozen once `evaluate_stage_11b8.py` completes. No post-hoc tuning on `S8` is permitted.
- **No fabricated reviewers:** Single-author source inspection is labeled `SINGLE_AUTHOR_SOURCE_INSPECTION` with `independent_human_raters: 0` and `inter_rater_agreement: "N/A"`.
- **No composite score:** Retrieval, abstention, structural citations, semantic review, and static extraction capabilities remain strictly separate.
