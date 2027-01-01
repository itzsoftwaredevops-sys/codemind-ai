# Stage 11B.8 — Reproduction Guide

All Stage 11B.8 experiments run **fully offline** at **`₦0` cost** with zero external LLM, SMTP, or cloud calls.

## 1. Prerequisites

- Python `.venv` with project dependencies installed (`scripts/verify_env.py`).
- Git repository with commits `bd3331e899ffc256d7f2a0ff97795757bd11763e` (`B0`) and `2200a3f` (`B1`) reachable.
- Pillow (`PIL`) installed for PNG chart generation (`matplotlib`/`cairosvg` not required).

## 2. Verify Immutable Historical Artifacts

```powershell
Get-FileHash docs/research/DATASET_REGISTRY.json, docs/research/DATASET_REGISTRY_V2.json, docs/research/DATASET_REGISTRY_V3.json, docs/research/evidence/stage-11b6-2027-01-01/SHA256SUMS.txt, docs/research/evidence/stage-11b7-2027-01-01/SHA256SUMS.txt -Algorithm SHA256
```

Expected digests match [`STAGE_11B_8_DATASET_AUDIT.md`](./STAGE_11B_8_DATASET_AUDIT.md) §1.

## 3. Reproduce Consumed Diagnostic Ablations (`20` Prompts)

```powershell
.\.venv\Scripts\python.exe scripts/run_retrieval_ablations.py
```

Writes `docs/research/RETRIEVAL_CONFIGURATION_MANIFEST.json` (`frozen_source_sha256s` match `embeddings.py` and `copilot_agent.py`).

## 4. Reproduce Frozen Untouched Evaluation (`6` Repos, `60` Prompts)

```powershell
.\.venv\Scripts\python.exe scripts/evaluate_stage_11b8.py
```

Outputs under `docs/research/evidence/stage-11b8-2027-01-01/`:
- `dataset_audit_v4.json`
- `static_regression_s8.json`
- `untouched_comparative_results.json`
- `bundle_manifest.json`, `run_log.txt`, `SHA256SUMS.txt`

## 5. Regenerate Charts & Refresh Bundle Checksums

```powershell
.\.venv\Scripts\python.exe scripts/generate_stage_11b8_charts.py
```

Generates `5` SVG + `5` PNG charts under `docs/research/evidence/stage-11b8-2027-01-01/charts/` and refreshes `SHA256SUMS.txt` across all `16` bundle files (including `untouched_semantic_review_single_author.json`).

## 6. Run Targeted & Full Regression Checks

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/test_stage11b8_copilot_reliability.py -v
.\.venv\Scripts\python.exe scripts/verify_env.py
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\mypy.exe apps/api/src apps/worker/src packages/analysis-core/src packages/language-adapters/src packages/ai-core/src
.\.venv\Scripts\python.exe -m pytest tests -v
pnpm audit --prod --json
pnpm audit --json
```
