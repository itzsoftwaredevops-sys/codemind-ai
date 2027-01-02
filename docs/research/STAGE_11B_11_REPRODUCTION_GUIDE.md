# Stage 11B.11 — Reproduction Guide

## Prerequisites
- Python `3.12+` (`.venv` tested on `3.14.5`) with editable packages installed (`language-adapters`, `analysis-core`, `ai-core`, `worker`, `api`, plus `pytest`, `ruff`, `mypy`, `pillow`)
- Git access to commit `28a4fbb73c57deec3553fb0d751d58ea400a51ff` (for verbatim `B4` extraction)
- Zero API keys, zero paid services, zero Docker needed for static/unit/evaluation reproduction (**₦0**).

## Reproducing Frozen Verification & Tests

```powershell
# 1. Verify frozen B5 SHA-256 digests match manifest
.\.venv\Scripts\python.exe -c "import hashlib,json,pathlib; m=json.loads(pathlib.Path('docs/research/B5_CONFIGURATION_MANIFEST.json').read_text()); print(all(hashlib.sha256(pathlib.Path(k).read_bytes()).hexdigest()==v for k,v in m['frozen_source_sha256s'].items()))"

# 2. Verify Stage 11B.11 evidence bundle checksums
.\.venv\Scripts\python.exe -c "import hashlib,pathlib; d=pathlib.Path('docs/research/evidence/stage-11b11-2027-01-02'); lines=[l.split(None,1) for l in (d/'SHA256SUMS.txt').read_text().splitlines() if l.strip()]; print(sum(hashlib.sha256((d/p.strip()).read_bytes()).hexdigest()==h for h,p in lines),'/',len(lines))"

# 3. Environment, lint, types & tests
.\.venv\Scripts\python.exe scripts/verify_env.py
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\mypy.exe apps/api/src apps/worker/src packages/analysis-core/src packages/language-adapters/src packages/ai-core/src
.\.venv\Scripts\pytest.exe tests -v

# 4. Regenerate all 10 SVG+PNG charts from committed JSON results
.\.venv\Scripts\python.exe scripts/generate_stage_11b11_charts.py
```

## Re-running Fresh 8-Repo Evaluation
Download the 8 pinned commit SHAs listed in `docs/research/evidence/stage-11b11-2027-01-02/real_world_s11_ground_truth.json` from `https://codeload.github.com/<full_name>/zip/<commit_sha>` into the disposable `RW_DIR` configured in `scripts/evaluate_stage_11b11.py` (never execute third-party code or install dependencies), run `.\.venv\Scripts\python.exe -u scripts/evaluate_stage_11b11.py`, then delete `RW_DIR`.
