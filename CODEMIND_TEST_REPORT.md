# CODEMIND AI — Test Execution Report

This document records **only actually executed tests, linters, type checks, and builds** along with observed outputs and environment details.

## Latest Run: Phase 5 Verification Suite

- **Date:** 2026-12-03
- **Environment:** Windows, Python `3.14.5` (`.venv`), Node.js `v24.19.0`, pnpm `12.8.1`, Git `2.55.0.windows.2`
- **Database & Job Mode Used in Integration Tests:** Temporary SQLite database migrated via `alembic upgrade head` (`0001_phase1` -> `0005_phase5`), `JOB_DISPATCH_MODE=inline`

### Executed Checks (`scripts/dev-check.ps1`)

| Check | Command | Result | Scope & Observed Output |
| :--- | :--- | :---: | :--- |
| Monorepo & Hygiene | `.\.venv\Scripts\python.exe scripts/verify_env.py` | PASS (exit 0) | Verified 20 required directories, 29 required files, `.env.example` keys, JSON/TOML syntax, no `.env` committed |
| Python Lint | `.\.venv\Scripts\ruff.exe check .` | PASS (exit 0) | `All checks passed!` across `apps/*`, `packages/*`, `scripts`, and `tests` |
| Python Type Check | `.\.venv\Scripts\mypy.exe apps/api/src apps/worker/src packages/analysis-core/src packages/language-adapters/src` | PASS (exit 0) | `Success: no issues found in 80 source files` |
| Python Unit & Integration Tests | `.\.venv\Scripts\python.exe -m pytest tests -v` | PASS (exit 0) | `40 passed`: Phase 0–4 suites (37) + 2 Phase 5 API/DB extractor unit tests + 1 Phase 5 end-to-end architecture/API/DB integration test |
| Frontend Type Check | `pnpm run typecheck:web` | PASS (exit 0) | `tsc --noEmit` (`strict: true`, `exactOptionalPropertyTypes: true`) across `@codemind/shared`, `@codemind/ui`, `@codemind/web` |
| Frontend Lint | `pnpm run lint:web` | PASS (exit 0) | `next lint`: `No ESLint warnings or errors` |
| Frontend Build | `pnpm run build:web` | PASS (exit 0) | `next build` compiled all 29 App Router routes cleanly (including React Flow `@xyflow/react` Architecture & ER routes) |

### Not Tested / Environmental Limitations

- **Live `semgrep` & `osv-scanner` Binary Execution:** Not executed locally because neither binary is installed on the Windows host (`KI-003`). Controlled `shell=False` subprocess wrapping, unavailable-tool degradation, and JSON normalization were verified in `tests/unit/test_phase4_security_debt.py`.
- **Live Celery + Redis Broker / PostgreSQL 16 / Docker Compose:** Not executed locally because Docker/Redis/PostgreSQL are not installed on the host (`KI-001`).
- **Browser End-to-End UI Automation (Playwright):** Not yet implemented (`KI-004`).
