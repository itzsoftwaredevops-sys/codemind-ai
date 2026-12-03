# CODEMIND AI — Test Execution Report

This document records **only actually executed tests, linters, type checks, and builds** along with observed outputs and environment details.

## Latest Run: Phase 9 Final Verification Suite

- **Date:** 2026-12-03
- **Environment:** Windows, Python `3.14.5` (`.venv`), Node.js `v24.19.0`, pnpm `12.8.1`, Git `2.55.0.windows.2`
- **Database & Job Mode Used in Integration Tests:** Temporary SQLite database migrated via `alembic upgrade head` (`0001_phase1` -> `0008_phase8`), `JOB_DISPATCH_MODE=inline`

### Executed Checks (`scripts/dev-check.ps1`)

| Check | Command | Result | Scope & Observed Output |
| :--- | :--- | :---: | :--- |
| Monorepo & Hygiene | `.\.venv\Scripts\python.exe scripts/verify_env.py` | PASS (exit 0) | Verified 20 required directories, 29 required files, `.env.example` keys, JSON/TOML syntax, no `.env` committed |
| Python Lint | `.\.venv\Scripts\ruff.exe check .` | PASS (exit 0) | `All checks passed!` across `apps/*`, `packages/*`, `scripts`, benchmark corpus, and `tests` |
| Python Type Check | `.\.venv\Scripts\mypy.exe apps/api/src apps/worker/src packages/analysis-core/src packages/language-adapters/src packages/ai-core/src` | PASS (exit 0) | `Success: no issues found in 105 source files` |
| Python Unit & Integration Tests | `.\.venv\Scripts\python.exe -m pytest tests -v` | PASS (exit 0) | `51 passed`: Phase 0–8 suites (49) + Phase 9 empirical benchmark gates & production hardening tests (`test_phase9_security_and_benchmarks.py`) |
| Empirical Benchmarks | `.\.venv\Scripts\python.exe scripts/run_benchmarks.py --write-evidence` | PASS (exit 0) | Micro-aggregate F1 = `1.0000` on labeled RQ1 (`6/6` edges, `4/4` endpoints, `3/3` DB rels) and RQ2 `CUSTOM_RULE` (`3/3`), `14/14` valid citations (`1.0`) |
| Frontend Type Check | `pnpm run typecheck:web` | PASS (exit 0) | `tsc --noEmit` (`strict: true`, `exactOptionalPropertyTypes: true`) across `@codemind/shared`, `@codemind/ui`, `@codemind/web` |
| Frontend Lint | `pnpm run lint:web` | PASS (exit 0) | `next lint`: `No ESLint warnings or errors` |
| Frontend Build | `pnpm run build:web` | PASS (exit 0) | `next build` compiled all 36 App Router routes cleanly |

### Not Tested / Environmental Limitations

- **Live External LLM API Calls (Gemini / Claude / OpenAI):** Not called over public internet (no real user API keys provided); all three REST adapters and end-to-end Copilot persistence were verified using `httpx.MockTransport`.
- **Live PostgreSQL `pgvector` Runtime Query Execution:** Tested with SQLite JSON column fallback in `alembic upgrade head` (`0006_phase6`) because PostgreSQL + Docker are absent on the host (`KI-001`).
- **Live `semgrep` & `osv-scanner` Binary Execution:** Not executed locally because neither binary is installed on the Windows host (`KI-005`).
- **Browser End-to-End UI Automation (Playwright):** Not yet implemented (`KI-004`).

---

## Latest Run: Phase 10 Workstream 10.1 Independent Audit Baseline

- **Date:** 2026-12-03
- **Audited Commit:** `70bff0e` (`main`)
- **CI Reference:** GitHub Actions Run `47011256029` passed both `Backend Lint, Types & Tests` (`Python 3.12.16`) and `Frontend Typecheck, Lint & Build` (`Node 22`).

| Check | Command | Result | Scope & Observed Output |
| :--- | :--- | :---: | :--- |
| Monorepo & Hygiene | `.\.venv\Scripts\python.exe scripts/verify_env.py` | PASS (exit 0) | Verified 20 directories and 29 files after Workstream 10.1 audit doc creation |
| Frontend Dependency Audit | `pnpm audit --prod` | FINDINGS (exit 1) | `5 vulnerabilities found` (`2 moderate`, `3 high` — transitive `postcss` advisories via `next`) |
| Host Tooling Availability | `Get-Command docker, psql, redis-cli, semgrep, osv-scanner` | UNAVAILABLE | None present on native Windows host; WSL has no installed distros |
