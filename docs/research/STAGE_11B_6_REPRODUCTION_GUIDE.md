# Stage 11B.6 — Reproduction Guide

All Stage 11B.6 evaluations run **100% locally** with **zero external LLM calls, zero external SMTP calls, zero cloud access, and ₦0 expenditure**. Untrusted repository code is never executed and dependencies inside evaluated repositories are never installed.

## 1. Prerequisites

- Repository checked out at `feat/stage-11b6-scientific-evaluation` (base `bd3331e899ffc256d7f2a0ff97795757bd11763e`, tree `b635cba285c6e48729f2a4dc3f479ce189199a91`).
- Python `.venv` configured (evaluated on Python `3.14.5`, `Windows-11-10.0.22000-SP0`).
- At least `500 MB` free disk space (enforced automatically by `--phase perf`).

## 2. Exact Reproduction Commands

```powershell
# 1. Verify metric implementations & v2.0.0 held-out SHA-256 zero-overlap
.\.venv\Scripts\python.exe -m pytest tests/unit/test_research_evaluation_metrics.py -v

# 2. Run Stage 11B.6 evaluation phases individually (or --phase all)
.\.venv\Scripts\python.exe scripts/evaluate_stage_11b6.py --phase audit
.\.venv\Scripts\python.exe scripts/evaluate_stage_11b6.py --phase validation
.\.venv\Scripts\python.exe scripts/evaluate_stage_11b6.py --phase held-out
.\.venv\Scripts\python.exe scripts/evaluate_stage_11b6.py --phase ai-review
.\.venv\Scripts\python.exe scripts/evaluate_stage_11b6.py --phase perf

# 3. Verify bundle integrity checksums
Get-Content docs/research/evidence/stage-11b6-2027-01-01/SHA256SUMS.txt

# 4. Run full repository regression gates
.\.venv\Scripts\python.exe scripts/verify_env.py
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\mypy.exe apps/api/src apps/worker/src packages/analysis-core/src packages/language-adapters/src packages/ai-core/src
.\.venv\Scripts\python.exe -m pytest tests -v
git diff --check
```

## 3. Outputs Written to `docs/research/evidence/stage-11b6-2027-01-01/`

| File | Description |
| :--- | :--- |
| `dataset_audit.json` | v1.0.0 synthetic overlap proof & v2.0.0 zero-overlap SHA-256 hashes |
| `validation_results.json` | Phase 9 `VALIDATION` reference (kept separate from held-out) |
| `held_out_results.json` | Per-repo & aggregated metrics across all 14 capabilities on 3 held-out repos |
| `ai_citation_review.json` | Raw top-6 rankings, actual `LOCAL_EXTRACTIVE` answers, structural checks, abstention & injection checks |
| `ai_semantic_review_single_author.json` | Separate single-author claim-level semantic review (6 rubric classes) |
| `performance_scale_results.json` | Cold vs warm multi-trial scaling telemetry (`100` / `1,000` / `5,000` source files) |
| `bundle_manifest.json` | Commit SHA, tree SHA, host specs, script SHA-256s |
| `run_log.txt` | Execution timestamps & phase completion log |
| `SHA256SUMS.txt` | SHA-256 checksums for every file in the bundle |

*(Note: Frozen academic baseline `academic-baseline-v1.0.0-rc.2` outside Git, `docs/research/DATASET_REGISTRY.json`, and blank `docs/research/CITATION_REVIEW_WORKSHEET.csv` remain untouched.)*
