# Stage 11B.5.1 — Research Evaluation Readiness Report

- **Date:** 2026-12-31
- **Target Milestone:** Preparing B.Sc. Software Engineering evaluation for **Stage 11B.6**
- **Academic Integrity:** **0 fabricated reviewers, 0 fabricated survey scores, 0 fabricated held-out metrics.**

## 1. Phase F — Dataset Splits & Anti-Leakage Registry

Created [`docs/research/DATASET_REGISTRY.json`](../research/DATASET_REGISTRY.json) separating **4** non-overlapping splits with all **13** required metadata fields per entry and reproducible `random_seed: 20261231` where synthetic:

| Split | Entries | Datasets | Purpose |
| :--- | :---: | :--- | :--- |
| `DEVELOPMENT` | `2` | `dev-public-sample-ts`, `dev-synthetic-small-py` | Unit checks & debugging |
| `VALIDATION` | `3` | `val-py-fastapi-service`, `val-ts-express-prisma`, `val-js-mixed-controls` | Rule/prompt validation (incl. negative & `undefined_denominator` controls) |
| `HELD_OUT` | `2` | `heldout-synthetic-medium-py`, `heldout-synthetic-large-py` | Reserved unbiased Stage 11B.6 scaling checks |
| `REAL_WORLD_PUBLIC` | `1` | `real-public-backend-1` (`itzsoftwaredevops-sys/Backend-1` @ `36dbce05`) | Live GitHub import verified; manual ground truth pending Stage 11B.6 |

Validated automatically by `test_dataset_registry_schema_no_leakage_and_blank_worksheet` (`tests/unit/test_research_evaluation_metrics.py`): zero duplicate `dataset_id`, zero duplicate `revision`, all 13 fields present on every entry, all 4 splits represented.

## 2. Phase G — Citation & Reasoning Evaluation Instruments

- **[`AI_REASONING_EVALUATION_RUBRIC.md`](../research/AI_REASONING_EVALUATION_RUBRIC.md):** 10 independent dimensions separating structural validity (`citation_path_validity`, `citation_line_range_validity`) from semantic quality (`citation_relevance`, `semantic_support`, `answer_completeness`, `unsupported_claim_rate`, `appropriate_abstention`, `recommendation_usefulness`, `provider_attribution_accuracy`, `response_latency`), 6 categorical support labels, and Cohen's kappa / Krippendorff's alpha multi-rater procedure.
- **[`CITATION_REVIEW_WORKSHEET.csv`](../research/CITATION_REVIEW_WORKSHEET.csv):** Clean **header-only** worksheet (`0` fabricated review rows; header verified by unit test).
- **[`GROUND_TRUTH_ANNOTATION_GUIDE.md`](../research/GROUND_TRUTH_ANNOTATION_GUIDE.md):** Independent annotation rules forbidding copying analyzer predictions, covering positive, negative, ambiguous, and unsupported constructs.

## 3. Ready for Stage 11B.6

1. Annotate a bounded subset of `real-public-backend-1` (plus 2–3 additional MIT/Apache-2.0 public repos) independently before running scoring.
2. Execute `scripts/run_research_evaluation.py --tier medium` and `--tier large` to record held-out synthetic metrics.
3. If `EXT-4` Gemini Free Tier key is authorized later, score `LOCAL_EXTRACTIVE` vs Gemini blindly on the exact same prompts using `CITATION_REVIEW_WORKSHEET.csv`.
