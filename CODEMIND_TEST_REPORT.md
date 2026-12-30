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

---

## Latest Run: Phase 10 Hardening, Playwright E2E & Scale Evaluation

- **Date:** 2026-12-03
- **Environment:** Windows 11 (`Windows-11-10.0.22000-SP0`), Python `3.14.5`, Node.js `v24.19.0`, pnpm `12.8.1`, Chrome/Playwright `1.65.2`

| Check | Command | Result | Scope & Observed Output |
| :--- | :--- | :---: | :--- |
| Monorepo & Hygiene | `.\.venv\Scripts\python.exe scripts/verify_env.py` | PASS (exit 0) | Verified `20` directories and `29` files |
| Python Lint | `.\.venv\Scripts\ruff.exe check .` | PASS (exit 0) | `All checks passed!` across all packages, apps, scripts, and tests |
| Python Type Check | `.\.venv\Scripts\mypy.exe apps/api/src apps/worker/src packages/analysis-core/src packages/language-adapters/src packages/ai-core/src` | PASS (exit 0) | `Success: no issues found in 106 source files` |
| Python Unit & Integration Tests | `.\.venv\Scripts\python.exe -m pytest tests -v` | `63 passed, 1 skipped` (exit 0) | `63` unit/integration tests passed; `test_live_infra_postgres_celery.py` skipped locally (`RUN_LIVE_INFRA_TESTS != 1`) |
| Playwright Browser E2E | `pnpm exec playwright test` | PASS (`3 passed`, `2.0m`) | Real Chromium driving live `uvicorn` (`localhost:8100`) + Next.js (`localhost:3100`): Workflows `A` (Auth/Verify/Reset), `B-F` (Workspaces/Projects/ZIP/Explorer/Analysis/Copilot/13-Sec MD & `%PDF-` Downloads/Compare), `G` (Cross-Tenant `403` isolation) |
| Frontend Typecheck / Lint / Build | `pnpm run typecheck:web && pnpm run lint:web && pnpm run build:web` | PASS (exit 0) | `tsc --noEmit` strict, `No ESLint warnings or errors`, `next build` compiled `36` routes (`Next.js 15.5.29`) |
| Scale & Concurrency Benchmarks | `.\.venv\Scripts\python.exe scripts/run_scale_benchmarks.py --write-evidence` | PASS (exit 0) | Small (`102` files): `1402.6 ms`, `6.32 MB`; Medium (`1,002` files): `14744.58 ms`, `53.89 MB`; Large (`5,002` files): `85633.56 ms`, `83.08 MB`; `4` concurrent jobs: `4284.74 ms` (`PHASE10_PERFORMANCE_RESULTS.md`) |
| Frontend Dependency Audit | `pnpm audit --prod` | FINDINGS (exit 1) | `postcss` advisories reduced from `4` to `0` (`pnpm-workspace.yaml` override); `1 high` advisory remains in `zod < 4.6.6` (`KI-007`) |

### Linux Container & Live Infrastructure Verification (GitHub Actions Run `47128551348`)

| Job / Check | Environment | Result | Observed Evidence |
| :--- | :--- | :---: | :--- |
| `postgres-pgvector-celery` (`test_live_infra_postgres_celery.py`) | `pgvector/pgvector:pg16`, `redis:7-alpine`, Celery worker (`RUN_LIVE_INFRA_TESTS=1`) | PASS (exit 0, `1m15s`) | `alembic upgrade head` (`0001`–`0008`), `CREATE EXTENSION vector`, `celery inspect ping`, live Redis-brokered task completion, and `pgvector` `<=>` cosine similarity query |
| `docker-worker-scanners` (`scripts/verify_live_scanners.py`) | Built `codemind-worker:ci` container (`python:3.12-slim`, non-root `codemind`) | PASS (exit 0) | `Semgrep 1.188.0` (`EXECUTED`, `1` pos / `0` neg), `OSV-Scanner 2.7.1` (`EXECUTED`, `40` CVEs across `requests`/`urllib3`/`certifi`/`idna`, `0` on clean control), `CUSTOM_RULE` (`2` pos / `0` neg), and `TOOL_UNAVAILABLE` missing-binary checks |

### Not Tested Against Public External APIs

- **Live External LLM Provider APIs (Gemini / Claude / OpenAI):** Not called over public internet (no owner API keys configured); adapters & `429`/`5xx` retries verified with `httpx.MockTransport` alongside live `LOCAL_EXTRACTIVE` RAG.

---

## Latest Run: Phase 11 Stage 11B Configuration & Deployment Readiness

- **Date:** 2026-12-03
- **Environment:** Windows 11, Python `3.14.5`, Node.js `v24.19.0`, pnpm `12.8.1`, Playwright `1.65.2`

| Check | Command | Result | Scope & Observed Output |
| :--- | :--- | :---: | :--- |
| Monorepo & Hygiene | `.\.venv\Scripts\python.exe scripts/verify_env.py` | PASS (exit 0) | Verified `20` directories and `29` files (`dev-check.ps1`) |
| Python Lint | `.\.venv\Scripts\ruff.exe check .` | PASS (exit 0) | `All checks passed!` across all packages, apps, scripts, and tests |
| Python Type Check | `.\.venv\Scripts\mypy.exe apps/api/src apps/worker/src packages/analysis-core/src packages/language-adapters/src packages/ai-core/src` | PASS (exit 0) | `Success: no issues found in 107 source files` |
| Python Unit & Integration Tests | `.\.venv\Scripts\python.exe -m pytest tests -v` | `69 passed, 1 skipped` (exit 0) | Includes `tests/unit/test_phase11_storage.py` (`3` passed via fake GCS client + local backend) and `tests/integration/test_phase11_deployment_readiness.py` (`3` passed covering `/api/v1/ready`, JSON logging, `INVITE_ONLY_REGISTRATION`, cookie `Domain`/`SameSite`); `test_live_infra_postgres_celery.py` skipped (`RUN_LIVE_INFRA_TESTS != 1`) |
| Frontend Typecheck / Lint / Build | `pnpm run typecheck:web && pnpm run lint:web && pnpm run build:web` | PASS (exit 0) | Strict `tsc`, `No ESLint warnings or errors`, Next.js `15.5.29` built `37` routes including dynamic `/api/v1/[...path]` |
| Playwright Browser E2E | `pnpm exec playwright test` | PASS (`3 passed`, `2.1m`) | Verified Chromium E2E Workflows `A`, `B-F`, and `G` after Stage 11B `/register` and backend edits |

### Not Tested in Stage 11B (Awaiting Stage 11C Authorization)

- **Live GCP Bucket / Cloud Run / App Hosting Rollout:** Not executed because no billable cloud resources or Firebase Blaze projects have been provisioned without owner approval (`KI-008`).
- **`api.Dockerfile` & `next build` (`NEXT_OUTPUT_STANDALONE=true`) Linux Container Build:** Not built locally (`docker` CLI absent on Windows host; `NEXT_OUTPUT_STANDALONE=true` deferred to Linux App Hosting buildpacks due to Windows `EPERM` symlink restrictions).

---

## Latest Run: Local Cinematic Redesign & Functional Parity Pass (`feat/codemind-ui-functional-parity`)

- **Date:** 2026-12-30
- **Branch / Base SHA:** `feat/codemind-ui-functional-parity` (base `ec774bd972d32f1da3b472964636da5828e69eaa`; preserved as 4 local commits)
- **Environment:** Windows 11, Python `3.14.5` (`.venv`), Node.js `v24.19.0`, pnpm `12.8.1`, Playwright `1.65.2`, Chrome

| Check | Command | Result | Scope & Observed Output |
| :--- | :--- | :---: | :--- |
| Monorepo & Hygiene | `.\.venv\Scripts\python.exe scripts/verify_env.py` | PASS (exit 0) | Verified `20` directories and `29` files |
| Python Lint | `.\.venv\Scripts\ruff.exe check .` | PASS (exit 0) | `All checks passed!` (after fixing `E501` in `reporting_service.py` / `test_functional_parity_api.py` and `I001` in `test_phase11_reporting_and_diff.py`) |
| Python Type Check | `.\.venv\Scripts\mypy.exe apps/api/src apps/worker/src packages/analysis-core/src packages/language-adapters/src packages/ai-core/src` | PASS (exit 0) | `Success: no issues found in 107 source files` |
| Python Unit & Integration Tests | `.\.venv\Scripts\python.exe -m pytest tests -v` | `77 passed, 1 skipped` (exit 0) | `57.63s`; includes new `test_public_sample_provenance.py` (`2`), `test_phase11_reporting_and_diff.py` (`3`), `test_functional_parity_api.py` (`3`); `test_live_infra_postgres_celery.py` skipped (`RUN_LIVE_INFRA_TESTS != 1`) |
| Frontend Type Check | `pnpm run typecheck:web` | PASS (exit 0) | Strict `tsc --noEmit` across `@codemind/shared`, `@codemind/ui`, `@codemind/web` |
| Frontend Lint | `pnpm run lint:web` | PASS (exit 0) | `0` errors, `7` expected `@next/next/no-img-element` warnings on local pre-optimized WebP brand assets |
| Frontend Production Build | `pnpm run build:web` | PASS (exit 0) | Next.js `15.5.29` built all `37` routes (`/` = `10.5 kB` / `140 kB` First Load JS, zero `metadataBase` warning) |
| Windows Standalone Check | `$env:NEXT_OUTPUT_STANDALONE="true"; pnpm run build:web` | WARNING (`EPERM`) | `Failed to copy traced files ... EPERM: operation not permitted, symlink` on Windows pnpm store; normal `pnpm run build:web` restored (`exit 0`) |
| Playwright Browser E2E | `pnpm run test:e2e` | PASS (`4 passed`, `5.1m`) | Workflows `0` (landing/sample/reduced-motion/brand/redirects/404, `23.8s`), `A` (auth, `22.2s`), `B-F` (upload/analysis/Architecture->Explorer->Return/`Ctrl+K`/tabs/Copilot/PDF+MD/Compare swap, `2.9m`), `G` (cross-tenant `403`, `11.7s`) |
| Production-Mode Smoke Test | `node scripts/verify_prod_smoke.mjs` | PASS (exit 0) | HTTP `200` on `/`, webpack JS chunk, `icon.webp` (`29726 B`), `logo.webp` (`19006 B`), `cover-banner.webp` (`24950 B`), `favicon.ico` (`6751 B`), proxied `/api/v1/ready` (`"ready"`) & `/api/v1/capabilities` |
| Visual & Responsive Audit | `node scripts/verify_responsive_ui.mjs` | PASS (exit 0) | `0` horizontal overflows across `320×640` through `1920×1080`; lab `LCP = 796 ms`, `CLS = 0`, `jsTransfer = 169,782 B` (`562,638 B` decoded) |
| Brand Asset Integrity | `.\.venv\Scripts\python.exe -m pytest tests/unit/test_brand_assets_integrity.py -v` | PASS (exit 0) | Verified exact SHA-256 byte-for-byte identity for all 3 original WebP marks & lowercase runtime copies plus valid PNG/ICO headers |
| Diff Hygiene | `git diff --check` | PASS (exit 0) | Zero whitespace/conflict marker errors |
