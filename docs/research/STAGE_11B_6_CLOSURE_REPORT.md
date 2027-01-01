# CODEMIND AI — Stage 11B.6 Closure Report

- **Date:** `2027-01-01`
- **Branch:** `feat/stage-11b6-scientific-evaluation` (branched locally from PR #2 head `bd3331e899ffc256d7f2a0ff97795757bd11763e`, tree `b635cba285c6e48729f2a4dc3f479ce189199a91`)
- **`main` Baseline:** `ecccc5723230e5d91c8ab9f8df2f6edc87b14bde` (tree `050dda3606ebeb4120b05b6b1e9025caf0b30d53`, **UNCHANGED**)
- **PR #2:** `OPEN`, `UNMERGED`, `CLEAN`, `5/5` CI green (**NOT modified or merged**)
- **Commits / Pushes / PRs / Tags / Releases / Deploys:** **`0`** (all Stage 11B.6 changes left uncommitted locally)
- **Authorized Expenditure:** **₦0** · **External LLM/SMTP Calls:** **`0`** · **Participants Contacted:** **`0`**

## 1. Completed Stage 11B.6 Deliverables

| Phase | Artifact | Status |
| :---: | :--- | :--- |
| A | Local branch `feat/stage-11b6-scientific-evaluation`, PR #2 read-only verified | DONE |
| B | [`STAGE_11B_6_EVALUATION_PROTOCOL.md`](./STAGE_11B_6_EVALUATION_PROTOCOL.md) (RQ1–RQ7, 10 fields/RQ, frozen pre-execution) | DONE |
| C | [`STAGE_11B_6_DATASET_AUDIT.md`](./STAGE_11B_6_DATASET_AUDIT.md), [`DATASET_REGISTRY_V2.json`](./DATASET_REGISTRY_V2.json), 3 independent held-out repos & manifests (`zero_overlap_verified: true`; v1.0.0 preserved) | DONE |
| D | Expanded [`scripts/run_research_evaluation.py`](../../scripts/run_research_evaluation.py) + hand-calculated edge-case tests in [`tests/unit/test_research_evaluation_metrics.py`](../../tests/unit/test_research_evaluation_metrics.py) | DONE |
| E–G | [`scripts/evaluate_stage_11b6.py`](../../scripts/evaluate_stage_11b6.py) + versioned result bundle [`evidence/stage-11b6-2027-01-01/`](./evidence/stage-11b6-2027-01-01/) (`8` artifacts + `SHA256SUMS.txt`) | DONE |
| H | [`usability/STAGE_11B_6_USABILITY_STUDY_PACKAGE.md`](./usability/STAGE_11B_6_USABILITY_STUDY_PACKAGE.md) (**`PREPARED, NOT CONDUCTED`**) | DONE |
| I–J | [`STAGE_11B_6_RESULTS.md`](./STAGE_11B_6_RESULTS.md), [`STAGE_11B_6_REPRODUCTION_GUIDE.md`](./STAGE_11B_6_REPRODUCTION_GUIDE.md), living doc updates, regression gates | DONE |

## 2. Result Bundle Checksums (`docs/research/evidence/stage-11b6-2027-01-01/SHA256SUMS.txt`)

- `ai_citation_review.json`: `d5d0046fd30ae9ee3e23c99fab8892ef92ca05267a735ef1acb93a350e02fc53`
- `ai_semantic_review_single_author.json`: `ac885bc66ad099515f180d00d0d82aa07b7fa24d74334a0a57327f85e61b18d3`
- `bundle_manifest.json`: `907bd08b8ba486f9acba49bc2bfc2df70293ca27a4f20b83886fe544b683222a`
- `dataset_audit.json`: `bd7d5a55dd26d95a989916d9f4a1c4e6c2ceacb16bf78bb52548079a3c95d1a8`
- `held_out_results.json`: `6a39aedf773f09b0784a308ba193cb11daae12ccb3bf43b2d8c9c7b19e4dede7`
- `performance_scale_results.json`: `91af6010f6fecf481e886e3f2d49876d2c65da82c46d64e98918c39af825ce9e`
- `run_log.txt`: `4dde64aa3991219f17f75d0ff42d6a1208705c68583fac519a8fb992d2d662f0`
- `validation_results.json`: `79adbcefe3d2d60ff76f045b905a7c4ac9373d6056178e8f775adc3df767a7e1`

## 3. Regression Verification (Local Windows, Uncommitted)

| Gate | Exit | Observed Result |
| :--- | :---: | :--- |
| `.\.venv\Scripts\python.exe scripts/verify_env.py` | `0` | `Verified 20 directories and 29 files.` |
| `.\.venv\Scripts\ruff.exe check .` | `0` | `All checks passed!` *(immutable held-out fixture ignores `["I001", "S602", "S603", "S607"]` in `pyproject.toml`)* |
| `.\.venv\Scripts\mypy.exe apps/api/src apps/worker/src packages/analysis-core/src packages/language-adapters/src packages/ai-core/src` | `0` | `Success: no issues found in 109 source files` |
| `.\.venv\Scripts\python.exe -m pytest tests -v` | `0` | **`95 passed, 1 skipped, 17 warnings in 190.89s (0:03:10)`** (`1` skipped = `test_live_infra_postgres_celery.py`; `17` upstream `langsmith` warnings) |
| `git diff --check` | `0` | Zero whitespace/conflict errors |

*(Frontend `tsc`/ESLint/build/Playwright were not re-run because zero frontend or runtime source files were modified in Stage 11B.6.)*

## 4. Recommended Next Milestone (Stage 11B.7)

1. Remediate the 3 real engineering weaknesses exposed by Stage 11B.6 (`api_extractor.py` custom Express router variable names, `embeddings.py`/`copilot_agent.py` stop-word filtering + abstention threshold + non-filler citation cutoff, and duplicate-window merging in `refactoring_engine.py`).
2. Add independent multi-repo ground-truth annotations on `real-public-backend-1` plus 2–3 MIT/Apache-2.0 public repositories.
3. Obtain institutional approval at Federal University Dutse before conducting the prepared usability study.
4. Keep `KI-013` Option 1 monitored (expires `2027-01-30`) and re-audit prior to any public deployment.
