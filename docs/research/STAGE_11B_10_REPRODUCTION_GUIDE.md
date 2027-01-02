# Stage 11B.10 — Reproduction Guide

All verification steps run offline except optional read-only PyPI/OSV `KI-013` reassessment and pinned GitHub tarball retrieval for third-party MIT repositories (`₦0` budget).

```powershell
# 1. Validate participant-clustered statistical script (SYNTHETIC self-test ONLY)
.\.venv\Scripts\python.exe scripts/analyze_study_results.py --self-test

# 2. Run quality & regression checks
.\.venv\Scripts\python.exe scripts/verify_env.py
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\mypy.exe apps/api/src apps/worker/src packages/analysis-core/src packages/language-adapters/src packages/ai-core/src
.\.venv\Scripts\python.exe -m pytest tests -v
pnpm audit --prod --json
pnpm audit --json
```

Real-world evaluation (`scripts/evaluate_stage_11b10_real_world.py`) expects the 5 pinned MIT repositories (`gothinkster/flask-realworld-example-app@4b95fb2227`, `miguelgrinberg/microblog@a975ef6486`, `expressjs/session@6f32312b6f`, `koajs/router@375e293c9d`, `lukeed/polka@c36cf8b5d1`) extracted via `safe_extract_zip` into `scratch/stage11b10_realworld_tmp/`. Raw results are archived in `docs/research/evidence/stage-11b10-2027-01-01/real_world_evaluation_results.json`.
