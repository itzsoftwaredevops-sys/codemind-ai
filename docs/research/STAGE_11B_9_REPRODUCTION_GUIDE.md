# Stage 11B.9 — Reproduction Guide

All Stage 11B.9 scripts run **fully offline** at **`₦0` cost** with zero external LLM, SMTP, or cloud calls.

```powershell
# 1. Reconcile Stage 11B.6–11B.8 raw metrics (0 discrepancies)
.\.venv\Scripts\python.exe scripts/reconcile_stage11b6_11b8_metrics.py

# 2. Run frozen B0–B4 comparative evaluation across 8 untouched S9 repos (80 prompts)
.\.venv\Scripts\python.exe scripts/evaluate_stage_11b9.py

# 3. Regenerate all 10 SVG + 10 PNG publication charts & refresh SHA256SUMS.txt
.\.venv\Scripts\python.exe scripts/generate_stage_11b9_charts.py

# 4. Run quality & regression gates
.\.venv\Scripts\python.exe scripts/verify_env.py
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\mypy.exe apps/api/src apps/worker/src packages/analysis-core/src packages/language-adapters/src packages/ai-core/src
.\.venv\Scripts\python.exe -m pytest tests -v
node --test tests/unit/test_shared_zod_schemas.mjs
pnpm audit --prod --json
pnpm audit --json
```
