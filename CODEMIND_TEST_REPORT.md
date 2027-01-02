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

---

## Latest Run: Stage 11B.2 Local Remediation & Verification Suite (Unstaged)

- **Date:** 2026-12-30
- **Branch / Base HEAD:** `feat/codemind-ui-functional-parity` (`53e51b607c16ebe5fa37ea2acdee053adf141e16`, tree `eb38889197af177d97d4ce7af896ab810abc6a66`, **zero staged / zero committed**)
- **Environment:** Windows, Python `3.14.5` (`.venv`), Node.js `v24.19.0`, pnpm `12.8.1`, Chrome `159.0.8154.113`, Playwright `1.65.2`

| Check | Command | Exit Code | Observed Result & Scope |
| :--- | :--- | :---: | :--- |
| Monorepo & Hygiene | `.\.venv\Scripts\python.exe scripts/verify_env.py` | `0` | `Verified 20 directories and 29 files.` |
| Python Lint | `.\.venv\Scripts\ruff.exe check .` | `0` | `All checks passed!` |
| Python Type Check | `.\.venv\Scripts\mypy.exe apps/api/src apps/worker/src packages/analysis-core/src packages/language-adapters/src packages/ai-core/src` | `0` | `Success: no issues found in 109 source files` |
| Python Unit & Integration Suite | `.\.venv\Scripts\python.exe -m pytest tests -v` | `0` | **`81 passed, 1 skipped, 17 warnings in 40.58s`** (includes new `test_email_workflows.py` `2/2` loopback SMTP + file capture + revocation; `1` skipped = `test_live_infra_postgres_celery.py`; all `17` warnings upstream `langsmith`) |
| Brand & Sample Provenance | `.\.venv\Scripts\python.exe -m pytest tests/unit/test_brand_assets_integrity.py tests/unit/test_public_sample_provenance.py -v` | `0` | `4 passed, 17 warnings in 4.46s`; exact SHA-256 confirmed for all 11 brand/icon files |
| Shared Zod v4 Schema Tests | `node --test tests/unit/test_shared_zod_schemas.mjs` | `0` | **`4/4 passed`** (`445.5 ms`; Node `MODULE_TYPELESS_PACKAGE_JSON` warning disclosed) |
| Frontend Dependency Audit | `pnpm audit --prod --json` | `1` | `info: 0, low: 0, moderate: 0, high: 0` (`GHSA-mrhx-c7xc-m3w5` cleared); `critical: 1` (`GHSA-jg5c-8mvg-5wph` on global CLI `pnpm 12.8.1`, non-runtime) |
| Frontend Type Check | `pnpm run typecheck:web` | `0` | Strict `tsc --noEmit` across `@codemind/shared`, `@codemind/ui`, `@codemind/web` |
| Frontend Lint | `pnpm run lint:web` | `0` | **`✔ No ESLint warnings or errors`** (`0` errors, `0` warnings; `next lint` deprecation noted) |
| Frontend Production Build | `pnpm run build:web` | `0` | Next.js `15.5.29` compiled `37` routes (`/` `10.6 kB` / `145 kB` First Load JS) |
| Production Smoke Test | `node scripts/verify_prod_smoke.mjs` | `0` | `PROD_SMOKE_OK`, zero `DEP0190`, HTTP `200` on `/`, chunks, brand assets, `favicon.ico`, proxied `/ready` & `/capabilities` |
| Portable Windows Package | `node scripts/verify_portable_web.mjs` | `0` | `PORTABLE_VERIFY_OK`, `strategy: "resolved-closure-copy"`, **`symlinkCount: 0`**, zero `DEP0190`, all `12` isolated temp-dir HTTP `200` checks passed |
| Responsive UI Audit | `node scripts/verify_responsive_ui.mjs` | `0` | `RESPONSIVE_VERIFY_OK`, `overflowCount: 0`, `pageErrorCount: 0`, `failedReqCount: 0`, `cls: 0.0012`, `lcpMs: 940` |
| Web Vitals Benchmark | `node scripts/benchmark_web_vitals.mjs --label=after` | `0` | Desktop LCP median `380 ms` (`max 960 ms`), CLS **`0.0012`** (from `0.099`); Mobile LCP median `360 ms` (`max 408 ms`), CLS **`0`**; Reduced-Motion CLS **`0.0012`** (from `0.1125`); `0` post-idle shifts/mutations |
| ER Multi-Density Check | `node tmp/ux-evidence/stage-11b-2/verify_er_densities.mjs` | `0` | `ER_DENSITY_VERIFY_OK`: `sparse` (`2`/`1`), `medium` (`3`/`2`), `dense` (`8`/`7`), exact graph-to-table equivalence, `mobileOverflow: false` |
| Playwright Browser E2E | `pnpm run test:e2e` | `0` | **`4 passed (5.0m)`** across Workflows `0`, `A`, `B-F`, `G` |

### Not Verified Locally in Stage 11B.2
- External SMTP inbox delivery (`KI-003` / `EXT-2` — `₦0` budget, no credentials).
- Live LLM provider API calls (Gemini/Claude/OpenAI — `httpx.MockTransport` contract tests only).
- Live GitHub OAuth / remote zipball imports (`mocked` SSRF/contract checks only).
- Live PostgreSQL `pgvector`, Redis, Celery, `Semgrep`, and `OSV-Scanner` on this Windows host (historically verified on Linux in GitHub Actions Run `47128551348`; **not** re-run on the Stage 11B.2 candidate).
- Python `pip-audit` / `safety` scan (neither package installed in `.venv`).
- Cloud provisioning / Firebase Blaze / GCP deployment (`EXT-1` — paused by owner, `₦0` authorized).

---

## Latest Run: Stage 11B.2.1 Candidate Preservation, `pnpm@12.31.0` Pin & Isolated `pip-audit`

- **Date:** 2026-12-31
- **Branch / Implementation Baseline (Commit 8):** `feat/codemind-ui-functional-parity` (`fc796e6c4058af3b8945a092ee312d386ae4e0dc`, tree `7ad3ff62f020cf23381b670c3c8081d918156898`)
- **Environment:** Windows, Python `3.14.5` (`.venv`), Node.js `v24.19.0`, repo-pinned **`pnpm 12.31.0`** (global `pnpm` left untouched at `12.8.1`), Chrome `159.0.8154.113`, Playwright `1.65.2`

| # | Check | Exit Code | Observed Result & Scope |
| :---: | :--- | :---: | :--- |
| 1 | `scripts/verify_env.py` | `0` | `Verified 20 directories and 29 files.` |
| 2 | `ruff check .` | `0` | `All checks passed!` |
| 3 | `mypy` (`apps/*`, `packages/*`) | `0` | `Success: no issues found in 109 source files` |
| 4 | `pytest tests -v` | `0` | **`81 passed, 1 skipped, 17 warnings in 125.73s`** (brand integrity, public sample provenance, loopback SMTP `2/2`; `1` skipped = live infra; `17` upstream `langsmith` warnings) |
| 5 | `node --test tests/unit/test_shared_zod_schemas.mjs` | `0` | **`4/4 passed`** (`3626.1 ms`) |
| 6 | `pnpm --version` (repo-scoped) | `0` | **`12.31.0`** (delegated via `package.json` `packageManager`) |
| 7 | `pnpm install --frozen-lockfile` | `0` | `Lockfile passes supply-chain policies` (`651 ms`) |
| 8 | `pnpm audit --prod --json` | `0` | **`0 info, 0 low, 0 moderate, 0 high, 0 critical`** (`98` prod/optional/toolchain deps; `GHSA-jg5c-8mvg-5wph` CLEARED) |
| 9 | `pnpm audit --json` (full incl. dev) | `1` | `7` findings (`2 low, 4 moderate, 1 high, 0 critical`) — **all `dev: true`** transitive ESLint packages (`minimatch`, `@isaacs/nonrecursive-glob-match`, `js-yaml`) |
| 10 | Isolated `pip-audit` (`%TEMP%\codemind_pip_audit_venv`) | `1` | `107` evaluated (`24` direct, `8` dev QA, `76` transitive; `1` editable skipped); **`0` direct runtime**, **`0` dev QA**, **`5` distinct transitive CVEs** (`orjson==3.13.0`: `4`, `pillow==13.0.0`: `1`; all `fix_versions: []` — see `KI-013`) |
| 11 | `pnpm run typecheck:web` | `0` | Strict `tsc --noEmit` across `@codemind/shared`, `@codemind/ui`, `@codemind/web` |
| 12 | `pnpm run lint:web` | `0` | `✔ No ESLint warnings or errors` (`next lint` deprecation note disclosed) |
| 13 | `pnpm run build:web` | `0` | Next.js `15.5.29`, `37` routes (`/` `10.6 kB` / `145 kB`) |
| 14 | Playwright E2E (`next start` prod build, `localhost:3100`/`8100`) | `0` | **`4 passed (1.3m)`** — `0` (`8.3s`), `A` (`11.3s`), `B-F` (`26.5s`), `G` (`15.9s`). *(Note: earlier `next dev` runs hit Windows cold-compile/15s timeouts under `task-3400`/`task-3425` with zero app defects — failure screenshot showed `Account created` rendered right after 15s.)* |
| 15 | Restore default `pnpm run build:web` | `0` | Default `.next` production build restored cleanly |
| 16 | `node scripts/verify_prod_smoke.mjs` | `0` | `PROD_SMOKE_OK` (re-verified after default build restore, zero `DEP0190`) |
| 17 | `node scripts/verify_responsive_ui.mjs` | `0` | `RESPONSIVE_VERIFY_OK`, `overflowCount: 0`, `pageErrorCount: 0`, `failedReqCount: 0`, `cls: 0.0012`, `lcpMs: 828` |
| 18 | `node scripts/verify_portable_web.mjs` | `0` | `PORTABLE_VERIFY_OK`, `symlinkCount: 0`, `12/12` isolated temp-dir HTTP `200` checks, zero `DEP0190` |
| 19 | `git diff --check` | `0` | Zero whitespace/conflict errors |

---

## Latest Run: Stage 11B.3 (PR #1 Linux CI) & Stage 11B.3.1 (Local Unstaged Hardening)

### Fresh Hosted Linux CI on PR #1 (`0580b2d` / synthetic merge `8e1595f`)
- **Run `52916232372` (`CODEMIND AI CI`):** `Frontend Typecheck, Lint & Build` (`163825314995`, `48s`, `SUCCESS`, `pnpm 12.31.0`, `0` ESLint warnings); `Backend Lint, Types & Tests` (`163825315533`, `59s`, `SUCCESS`, `81 passed, 1 skipped in 13.42s`).
- **Run `52916232371` (`CODEMIND AI Infra & Scanner Verification`):** `PostgreSQL (pgvector), Redis & Celery Verification` (`163825314419`, `1m22s`, `SUCCESS`, Alembic `0001`–`0008`, `pgvector`, Celery `pong`, **`1 passed in 2.46s`**); `Docker Worker & Real Semgrep/OSV Verification` (`163825314691`, `1m23s`, `SUCCESS`, `Semgrep 1.190.0` `1`/`0`, `OSV-Scanner 2.7.1` `40`/`0`, `CUSTOM_RULE` `2`/`0`, `TOOL_UNAVAILABLE` verified).

### Stage 11B.3.1 Local Verification (Unstaged Over `0580b2d` — Pending Fresh Hosted CI)

| Check | Exit Code | Observed Result |
| :--- | :---: | :--- |
| `scripts/verify_env.py` | `0` | `Verified 20 directories and 29 files.` |
| `ruff check .` | `0` | `All checks passed!` |
| `mypy` (`apps/*`, `packages/*`) | `0` | `Success: no issues found in 109 source files` |
| `pytest tests -v` | `0` | **`84 passed, 1 skipped, 17 warnings in 125.93s`** (incl. new `test_dependency_safety_controls.py` `3/3`, `brand`, `provenance`, `email`) |
| `node --test tests/unit/test_shared_zod_schemas.mjs` | `0` | `4/4 passed` (`2797.8 ms`) |
| `pnpm install --frozen-lockfile` | `0` | Passed supply-chain policies (`271 ms`, `pnpm 12.31.0`) |
| `pnpm audit --prod --json` | `0` | **`0/0/0/0/0`** (`98` packages) |
| `pnpm audit --json` (full incl. dev) | `0` | **`0/0/0/0/0`** (`449` packages; all `7` dev-only ESLint advisories cleared) |
| Isolated `pip-audit 2.10.1` + OSV API (`packaging==26.4`) | `1` / `{}` | **`108/108` non-editable accounted** (`107` via `pip-audit` + `1` via `api.osv.dev`); `0` direct, `0` dev QA, `5` distinct unfixed transitive CVEs (`KI-013`) |
| `pnpm run typecheck:web` / `lint:web` / `build:web` | `0` / `0` / `0` | Strict `tsc`, `0` ESLint warnings/errors, `37` routes (`Next.js 15.5.29`) |
| Playwright E2E (`next start` prod build) | `0` | **`4 passed (1.7m)`** across Workflows `0`, `A`, `B-F`, `G` |
| Restore default `pnpm run build:web` | `0` | Default `.next` restored cleanly |
| `node scripts/verify_prod_smoke.mjs` | `0` | `PROD_SMOKE_OK`, zero `DEP0190` |
| `node scripts/verify_responsive_ui.mjs` | `0` | `overflowCount: 0`, `pageErrorCount: 0`, `failedReqCount: 0`, `cls: 0.0012`, `lcpMs: 1208` |
| `node scripts/verify_portable_web.mjs` | `0` | `PORTABLE_VERIFY_OK`, `symlinkCount: 0`, `12/12` HTTP `200`, zero `DEP0190` |
| Local Workflow YAML validation (`yaml.safe_load` + assertions) | `0` | `WORKFLOW_VALIDATION_OK` (`ci.yml`, `ci-infra-and-scanners.yml`, `deploy-gcp-staging.yml`) |

---

## Latest Run: Stage 11B.4 (Post-Merge `main` CI) & Stage 11B.5 (Uncommitted Verification Suite)

### Post-Merge Hosted Linux CI on `main` (`ecccc5723230e5d91c8ab9f8df2f6edc87b14bde` — `5/5` Green, `0` Annotations)
- **Run `52977891623` (`CODEMIND AI CI`):** `Backend Lint, Types & Tests` (`164029557550`, `1m23s`, `SUCCESS`, **`84 passed, 1 skipped in 17.30s`**, `WORKFLOW_YAML_OK`, `[]`); `Frontend Typecheck, Lint & Build` (`164029557924`, `44s`, `SUCCESS`, `pnpm v12.31.0`, `# pass 4` Zod, `No known vulnerabilities found`, `0` ESLint warnings, `[]`); `Production Smoke & Playwright E2E (Linux Chromium)` (`164030247367`, `1m56s`, `SUCCESS`, **`4 passed (14.5s)`**, `PROD_SMOKE_OK`, `[]`).
- **Run `52977891620` (`CODEMIND AI Infra & Scanner Verification`):** `PostgreSQL (pgvector), Redis & Celery Verification` (`164029557202`, `1m21s`, `SUCCESS`, Alembic `0001`–`0008`, `pong`, **`1 passed in 2.68s`**, `[]`); `Docker Worker & Real Semgrep/OSV Verification` (`164029556815`, `1m43s`, `SUCCESS`, `Semgrep 1.190.0` `1` pos, `OSV-Scanner 2.7.1` `40` pos, `CUSTOM_RULE` `2`/`0`, `TOOL_UNAVAILABLE` verified, `[]`).

### Stage 11B.5 Local Regression & Live Public GitHub Run (`feat/stage-11b5-integration-verification`, Unstaged over `ecccc57`)

| Check | Exit Code | Observed Result |
| :--- | :---: | :--- |
| `scripts/verify_env.py` | `0` | `Verified 20 directories and 29 files.` |
| `ruff check .` | `0` | `All checks passed!` *(fixed 10 initial style items in new scripts/test)* |
| `mypy` (`apps/*`, `packages/*`) | `0` | `Success: no issues found in 109 source files` |
| `pytest tests -v` | `0` | **`91 passed, 1 skipped, 17 warnings in 54.45s`** (incl. new `test_github_connector_verification.py` `2/2`, `test_ai_provider_contracts.py` `3/3`, `test_research_evaluation_metrics.py` `2/2`; `1` skipped = live infra; `17` upstream `langsmith` warnings) |
| `scripts/verify_live_github.py` (LIVE public `Backend-1` @ `36dbce05`) | `0` | **`overall_status: "PASS"`**, `258.09s`, `temp_cleaned: true`, `15/15` checks (`10` core calls, `44/60` remaining) |
| `scripts/run_research_evaluation.py --tier small` | `0` | `1.0` P/R/F1 on labeled manifests (`undefined_denominator: true` on empty negative controls), `8/8` edges & `8/8` routes on synthetic `small`, `temp_cleaned: true` |
| `node --test tests/unit/test_shared_zod_schemas.mjs` | `0` | `4/4 passed` (`1369.4 ms`) |
| `pnpm install --frozen-lockfile` (`pnpm 12.31.0`) | `0` | `Lockfile passes supply-chain policies` (`422 ms`) |
| `pnpm audit --prod --json` / `pnpm audit --json` | `0` / `0` | **`0/0/0/0/0`** (`98` prod) & **`0/0/0/0/0`** (`449` full) |
| `api.osv.dev/v1/querybatch` (`108/108` Python) | `0` | `108` submitted / `108` evaluated; exact `2` vulnerable transitive packages (`orjson==3.13.0`, `pillow==13.0.0`, `KI-013`), zero new advisories |
| `pnpm run typecheck:web` / `lint:web` / `build:web` | `0` / `0` / `0` | Strict `tsc`, `✔ No ESLint warnings or errors`, `37` routes (`Next.js 15.5.29`) |
| Playwright E2E (`next start`, `E2E_REUSE_SERVER=1`) | `0` | **`4 passed (25.0s)`** (`2.3s`, `3.7s`, `15.2s`, `1.6s`) |
| Restore default `pnpm run build:web` | `0` | Default `.next` restored cleanly |
| `node scripts/verify_prod_smoke.mjs` | `0` | `PROD_SMOKE_OK` |
| `node scripts/verify_responsive_ui.mjs` | `0` | `RESPONSIVE_VERIFY_OK`, `overflowCount: 0`, `pageErrorCount: 0`, `failedReqCount: 0`, **`lcpMs: 544`**, **`cls: 0.0012`** |
| `node scripts/verify_portable_web.mjs` | `0` | `PORTABLE_VERIFY_OK`, `symlinkCount: 0`, `12/12` HTTP `200` checks |
| Workflow YAML validation & `git diff --check` | `0` / `0` | `WORKFLOW_VALIDATION_OK`, zero whitespace defects |

---

## Latest Run: Stage 11B.5.1 (Integration Reliability, Process Restart & Research Readiness)

- **Date:** 2026-12-31
- **Branch / Base HEAD:** `feat/stage-11b5-integration-verification` (over preserved Stage 11B.5 commits `5e2b3a0`..`de7364e`)
- **Environment:** Windows 11, Python `3.14.5` (`.venv`), Node.js `v24.19.0`, pnpm `12.31.0`, Playwright `1.65.2`, Chromium

| Check | Exit Code | Observed Result & Scope |
| :--- | :---: | :--- |
| `scripts/verify_env.py` | `0` | `Verified 20 directories and 29 files.` (`CODEMIND AI Phase 0 verification PASSED.`) |
| `ruff check .` | `0` | `All checks passed!` *(re-verified after resolving `E501` in `github_connector.py` & `S603`/wrapping in `test_process_restart_persistence.py`)* |
| `mypy` (`apps/*`, `packages/*`) | `0` | `Success: no issues found in 109 source files` |
| `pytest tests -v` (`task-4099` + re-run) | `0` (re-run) | `92 passed, 1 failed, 1 skipped` in initial full run (`test_process_restart_persistence.py` failed on missing `PYTHONPATH`); after adding explicit `PYTHONPATH` + log capture, standalone `test_process_restart_persistence.py` passed **`1 passed, 17 warnings in 109.49s`** (`93` passing executable tests total; `1` skipped = `test_live_infra_postgres_celery.py`; `17` upstream `langsmith` warnings) |
| `node --test tests/unit/test_shared_zod_schemas.mjs` | `0` | `4/4 passed` (`1494 ms`) |
| `pnpm install --frozen-lockfile` (`pnpm 12.31.0`) | `0` | Lockfile passed supply-chain policies (`922 ms`) |
| `pnpm audit --prod --json` / `pnpm audit --json` | `0` / `0` | **`0/0/0/0/0`** (`98` prod) & **`0/0/0/0/0`** (`449` full) |
| `api.osv.dev/v1/querybatch` (`108/108` Python) | `0` | `108/108` evaluated; exact `2` vulnerable transitive packages (`orjson==3.13.0`, `pillow==13.0.0`, `KI-013` Option 1 expiring `2027-01-30`), zero new advisories |
| `pnpm run typecheck:web` / `lint:web` / `build:web` | `0` / `0` / `0` | Strict `tsc`, `0` ESLint warnings/errors, `37` routes (`Next.js 15.5.29`, default build restored) |
| Playwright E2E (`next start`, `E2E_REUSE_SERVER=1`) | `0` | **`4 passed (1.4m)`** — `0` (`7.8s`), `A` (`10.2s`), `B-F` (`27.4s`), `G` (`6.0s`) |
| `node scripts/verify_prod_smoke.mjs` | `0` | **`PROD_SMOKE_OK`** (`1m4s` standalone re-run after initial timeout during busy batch; HTTP `200` on `/`, webpack chunk, `icon.webp`, `logo.webp`, `cover-banner.webp`, `favicon.ico`, proxied `/ready` & `/capabilities`) |
| `node scripts/verify_responsive_ui.mjs` | `0` | `RESPONSIVE_VERIFY_OK`, `overflowCount: 0`, `pageErrorCount: 0`, `failedReqCount: 0`, `lcpMs: 1456`, `cls: 0.0012` |
| `node scripts/verify_portable_web.mjs` | `0` | `PORTABLE_VERIFY_OK`, `symlinkCount: 0`, `12/12` isolated temp-dir HTTP `200` checks |
| Workflow YAML validation & `git diff --check` | `0` / `0` | `WORKFLOW_VALIDATION_OK`, zero whitespace defects |

> **Note:** Initial `verify_prod_smoke.mjs` inside the combined 24-minute batch timed out waiting for `http://localhost:8000/api/v1/health`; standalone re-run immediately passed (`PROD_SMOKE_OK`, exit `0`). Fresh hosted Linux CI results on PR #2 (`bd3331e`, synthetic merge `528fcde`): Runs `53039428569` & `53039428619` passed `5/5` jobs (`0` annotations; `93 passed, 1 skipped in 20.68s`, Playwright `4 passed (13.3s)`, `PROD_SMOKE_OK`, Postgres/pgvector/Redis/Celery `1 passed in 2.43s`, `Semgrep 1.190.0` `1`/`0`, `OSV-Scanner 2.7.1` `40`/`0`).

---

## Latest Run: Stage 11B.6 (Scientific Evaluation — Local Uncommitted)

- **Date:** `2027-01-01`
- **Branch / Base HEAD:** `feat/stage-11b6-scientific-evaluation` (`bd3331e899ffc256d7f2a0ff97795757bd11763e`, tree `b635cba285c6e48729f2a4dc3f479ce189199a91`, **`0` commits / `0` staged**)
- **Environment:** `Windows-11-10.0.22000-SP0`, Python `3.14.5` (`.venv`), `8` CPUs

| Check | Exit Code | Observed Result & Scope |
| :--- | :---: | :--- |
| `scripts/verify_env.py` | `0` | `CODEMIND AI Phase 0 verification PASSED.` (`Verified 20 directories and 29 files.`) |
| `ruff check .` | `0` | `All checks passed!` *(after adding `per-file-ignores` for immutable seeded held-out fixtures `["I001", "S602", "S603", "S607"]` in `pyproject.toml`)* |
| `mypy` (`apps/*`, `packages/*`) | `0` | `Success: no issues found in 109 source files` |
| `pytest tests -v` | `0` | **`95 passed, 1 skipped, 17 warnings in 190.89s (0:03:10)`** (incl. `5/5` in `test_research_evaluation_metrics.py` covering all 12 edge cases + v2.0.0 held-out SHA-256 zero-overlap; `1` skipped = `test_live_infra_postgres_celery.py`; `17` upstream `langsmith` warnings) |
| `scripts/evaluate_stage_11b6.py --phase audit/validation/held-out/ai-review/perf` | `0` | All `5` phases completed cleanly (`8/8` bundle artifacts + `SHA256SUMS.txt` under `docs/research/evidence/stage-11b6-2027-01-01/`; `8/8` scale trials `failures=0`, `temp_cleaned=true`) |
| `git diff --check` | `0` | Zero whitespace/conflict marker errors |

> **Not Re-Run in Stage 11B.6:** Frontend TypeScript, ESLint, Next.js build, Playwright E2E, and production smoke checks were not re-run because Stage 11B.6 modified zero frontend, API, or worker runtime files. External LLMs (`EXT-4`), external SMTP (`EXT-2`), authenticated GitHub (`EXT-3b`), and cloud provisioning (`EXT-1`) remain `BLOCKED` / paused (**₦0** spent).

---

## Latest Run: Stage 11B.7 (Defect Remediation & Untouched Re-Evaluation — Local Uncommitted)

- **Date:** `2027-01-01`
- **Branch / Base HEAD:** `feat/stage-11b7-remediation-reevaluation` (`bd3331e899ffc256d7f2a0ff97795757bd11763e`, tree `b635cba285c6e48729f2a4dc3f479ce189199a91`, **`0` commits / `0` staged**)
- **Environment:** `Windows-11-10.0.22000-SP0`, Python `3.14.5` (`.venv`), `8` CPUs

| Check | Exit Code | Observed Result & Scope |
| :--- | :---: | :--- |
| `scripts/verify_env.py` | `0` | `CODEMIND AI Phase 0 verification PASSED.` (`Verified 20 directories and 29 files.`) |
| `ruff check .` | `0` | `All checks passed!` *(re-verified after wrapping 2 `E501` lines in `scripts/evaluate_stage_11b7.py`)* |
| `mypy` (`apps/*`, `packages/*`) | `0` | `Success: no issues found in 110 source files` |
| `pytest tests -v` | `0` | **`100 passed, 1 skipped, 17 warnings in 150.33s (0:02:30)`** (incl. `5/5` in `test_stage11b7_remediations.py` covering `KI-014`, `KI-015`, `KI-016`, and canonical ecosystem taxonomy; `1` skipped = `test_live_infra_postgres_celery.py`; `17` upstream `langsmith` warnings) |
| `pnpm audit --prod --json` / `pnpm audit --json` | `0` / `0` | `{'info': 0, 'low': 0, 'moderate': 0, 'high': 0, 'critical': 0}` (both) |
| PyPI + OSV `KI-013` live recheck | `0` | `orjson==3.13.0` (`pypi_latest=3.13.0`, `8` OSV entries = `4` CVEs); `pillow==13.0.0` (`pypi_latest=13.0.0`, `1` OSV entry `GHSA-rr9w-vmjp-9cg9`) — no published fix yet, remains monitored |
| `scripts/evaluate_stage_11b7.py` | `0` | `STAGE_11B7_EVAL_OK` (`8` bundle artifacts + `SHA256SUMS.txt` under `docs/research/evidence/stage-11b7-2027-01-01/`; `zero_overlap_verified: true`) |
| `git diff --check` | `0` | Zero whitespace/conflict errors |

> **Not Re-Run in Stage 11B.7:** Frontend TypeScript, ESLint, Next.js build, and Playwright E2E were not re-run because zero frontend files (`apps/web`, `packages/ui`, `packages/shared`) were modified. Note: wrapping 2 lines in `scripts/evaluate_stage_11b7.py` after the evaluation run means its file SHA-256 differs slightly from the recorded pre-wrap script digest in `bundle_manifest.json` without changing any evaluation logic or outputs.

---

## Latest Run: Stage 11B.8 (Evidence-Grounded Abstention & Comparative Evaluation — Local Verified)

- **Date:** `2027-01-01`
- **Branch / Base HEAD:** `feat/stage-11b8-evidence-grounding` (over preserved Stage 11B.6/11B.7 commits `44e8bc1`..`93bd6ca`, tree `8af9ae77ceefeaef347d6615f31a534465f6e6fb`)
- **Environment:** `Windows-11-10.0.22000-SP0`, Python `3.14.5` (`.venv`), `8` CPUs

| Check | Exit Code | Observed Result & Scope |
| :--- | :---: | :--- |
| `scripts/verify_env.py` | `0` | `CODEMIND AI Phase 0 verification PASSED.` (`Verified 20 directories and 29 files.`) |
| `ruff check .` | `0` | `All checks passed!` *(after resolving 22 line-length / 1 unused-import items in new Stage 11B.8 scripts)* |
| `mypy` (`apps/*`, `packages/*`) | `0` | `Success: no issues found in 110 source files` |
| `pytest tests -v` | `0` | **`104 passed, 1 skipped, 17 warnings in 209.51s (0:03:29)`** (incl. `4/4` `test_stage11b8_copilot_reliability.py`, `5/5` `test_stage11b7_remediations.py`, `3/3` `test_dependency_safety_controls.py`, `2/2` `test_brand_assets_integrity.py`, `1/1` `test_process_restart_persistence.py`; `1` skipped = `test_live_infra_postgres_celery.py`; `17` upstream `langsmith` warnings) |
| `pnpm audit --prod --json` / `pnpm audit --json` | `0` / `0` | `{"info":0,"low":0,"moderate":0,"high":0,"critical":0}` (both) |
| PyPI + OSV `KI-013` live recheck (`2027-01-01`) | `0` | `orjson==3.13.0` (`pypi_latest=3.13.0`, `8` OSV entries = `4` CVEs); `pillow==13.0.0` (`pypi_latest=13.0.0`, `1` OSV entry `GHSA-rr9w-vmjp-9cg9`) — no published fix yet; Option 1 active through `2027-01-30` |
| `scripts/evaluate_stage_11b8.py` (Frozen `B2` verified) | `0` | `6` untouched repos, `60` prompts (`B0`–`B3`): `B2` Abstention F1 **`0.9268`**, Citations **`57`** (`0` redundant), `6/6` Phase I automated targets met; static regression `1.0000` (`6/6` EM) on all `9` populated capabilities + clean negative control `0/0/0` (`6/6` EM) |
| `scripts/generate_stage_11b8_charts.py` | `0` | `10` charts (`5` SVG + `5` PNG) under `docs/research/evidence/stage-11b8-2027-01-01/charts/`; `SHA256SUMS.txt` (`16` files, digest `515e9515708a1d2978c89dcb92fece914db269e049f4e07a3d475561e86e2527`) |
| Secret regex scan & `git diff --check` | `0` / `0` | `SECRET_HITS= []`, zero whitespace/conflict marker errors |

> **Not Re-Run in Stage 11B.8:** Frontend TypeScript, ESLint, Next.js build, and Playwright E2E were not re-run because zero frontend files (`apps/web`, `packages/ui`, `packages/shared`) were modified. External LLMs (`EXT-4`), external SMTP (`EXT-2`), authenticated GitHub (`EXT-3b`), and cloud provisioning (`EXT-1`) remain `BLOCKED` / paused (**₦0** spent).

---

## Latest Run: Stage 11B.9 (Final Copilot Reliability `B4`, Reconciliation & Untouched `S9`)

- **Date:** `2027-01-01` · **Branch:** `feat/stage-11b9-reliability-consolidation` (over `e2001553a150b0a34629256f325fed40321faa10`)

| Check | Exit Code | Observed Result & Scope |
| :--- | :---: | :--- |
| `scripts/verify_env.py` | `0` | `CODEMIND AI Phase 0 verification PASSED.` (`20` dirs, `29` files) |
| `ruff check .` | `0` | `All checks passed!` |
| `mypy` (`apps/*`, `packages/*`) | `0` | `Success: no issues found in 110 source files` |
| `pytest tests -v` | `0` | **`108 passed, 1 skipped, 17 warnings in 251.27s (0:04:11)`** (`4/4` `test_stage11b9_copilot_b4.py`, `4/4` `test_stage11b8_copilot_reliability.py`, `5/5` `test_stage11b7_remediations.py`, `3/3` `test_dependency_safety_controls.py`, `2/2` `test_brand_assets_integrity.py`, `1/1` `test_process_restart_persistence.py`; `1` skipped = `test_live_infra_postgres_celery.py`; `17` upstream `langsmith` warnings) |
| `node --test tests/unit/test_shared_zod_schemas.mjs` | `0` | `4/4 passed` (`2877 ms`) |
| `pnpm install --frozen-lockfile` (`pnpm 12.31.0`) | `0` | Lockfile up to date, passed supply-chain policies |
| `pnpm audit --prod --json` / `pnpm audit --json` | `0` / `0` | `{"info":0,"low":0,"moderate":0,"high":0,"critical":0}` (both) |
| `KI-013` live PyPI/OSV recheck (`2027-01-01`) | `0` | `orjson==3.13.0` (`pypi_latest=3.13.0`, `8` OSV entries); `pillow==13.0.0` (`pypi_latest=13.0.0`, `1` OSV entry `GHSA-rr9w-vmjp-9cg9`) — unpatched; Option 1 expires `2027-01-30` |
| `scripts/evaluate_stage_11b9.py` (`B0`–`B4`, `80` `S9` prompts) | `0` | `B4` Abst. F1 **`0.8889`**, Cov **`0.9184`**, FP **`13/16`**, Dec **`3/3`**, Meta **`6/8`**, Redund **`0`**; static regression `1.0000` (`8/8` EM) |
| `scripts/generate_stage_11b9_charts.py` | `0` | `20` files (`10` SVG + `10` PNG); `SHA256SUMS.txt` (`26` files, `361b94e80e8434c10c83e28d38e8d9d9471b6c88635d284eb7abc7a12abcdedd`) |
| Secret regex scan & `git diff --check` | `0` / `0` | `SECRET_HITS= []`, zero whitespace errors |

> **Deferred to Hosted Linux CI:** Heavy local Next.js production build & Playwright Chromium E2E were deferred to fresh hosted GitHub Actions CI due to `~82 MB` free physical RAM on the Windows host (zero frontend files modified).

---

## Latest Run: Stage 11B.10 (PR #3 Merge, Real-World Legacy Eval & Study Tooling — Uncommitted)

- **Date:** `2027-01-02` · **Branch:** `research/stage-11b10-independent-validation` (`HEAD = 28a4fbb73c57deec3553fb0d751d58ea400a51ff`)

| Check | Exit Code | Observed Result & Scope |
| :--- | :---: | :--- |
| Post-merge `main` CI (PR #3 @ `28a4fbb7`) | `0` | **`5/5` `success`**: Runs `53120442417` (`164494248623`, `164494248919`, `164494624813`) & `53120442356` (`164494248588`, `164494248856`) |
| `scripts/verify_env.py` | `0` | `CODEMIND AI Phase 0 verification PASSED.` (`20` dirs, `29` files) |
| `ruff check .` | `0` | `All checks passed!` *(after adding `# noqa: S311` on deterministic bootstrap seed & wrapping 3 `E501` lines in Stage 11B.10 scripts)* |
| `mypy` (`apps/*`, `packages/*`) | `0` | `Success: no issues found in 110 source files` |
| `scripts/analyze_study_results.py --self-test` | `0` | Synthetic arithmetic check passed (`SUS=100`, `kappa=0.5`, `weighted_kappa=0.8`, `n(dz=0.5)=34`, `n(dz=0.8)=15`; excluded from academic findings) |
| `pytest tests -v` | `0` | **`110 passed, 1 skipped, 17 warnings in 162.82s (0:02:42)`** (incl. `2/2` `test_stage11b10_study_analysis.py`; `1` skipped = `test_live_infra_postgres_celery.py`; `17` upstream `langsmith` warnings) |
| `scripts/evaluate_stage_11b10_real_world.py` | `0` | `5` verified-MIT legacy repos: `73/73` valid citations, `5/5` sampled Flask routes, `2/2` DB tables, `74/74` grounded refactoring paths, `5/5` MD reports, abstention `F1=0.4615` (`3/0/7/12`, `P=1.0`, `R=0.3`); temp dir removed |
| `pnpm audit --prod --json` / `pnpm audit --json` | `0` / `0` | `{"info":0,"low":0,"moderate":0,"high":0,"critical":0}` (both) |
| `KI-013` live PyPI/OSV recheck (`2027-01-02`) | `0` | `orjson==3.13.0` (`pypi_latest=3.13.0`, `8` OSV entries); `pillow==13.0.0` (`pypi_latest=13.0.0`, `1` OSV entry `GHSA-rr9w-vmjp-9cg9`) — unpatched; Option 1 expires `2027-01-30` (NOT auto-renewed) |
| Secret regex scan & `git diff --check` | `0` / `0` | `SECRET_HITS= []`, zero whitespace errors |
| Historical integrity check | `0` | All `5` prior `SHA256SUMS.txt` / manifest files verified **byte-exact** (`crlf_match=True`, `eq_lf_vs_blob=True` after `git checkout main` LF normalization); `embeddings.py`, `copilot_agent.py`, `python_adapter.py`, `v1`–`v3`, `academic-baseline-v1.0.0-rc.2` (`5` items), and `codemind-research-baseline-b4-2027` (`121` files) intact |

---

## Latest Run: Stage 11B.11 (Real-World `B5` Grounding, Dependency & Entry-Point Intelligence)

- **Date:** `2027-01-02` · **Branch:** `feat/stage-11b11-real-world-grounding` (branched from preserved Stage 11B.10 `50a0392`, merged `origin/main` PR #4 `45cac9b` at `191adc6`)

| Check | Exit Code | Observed Result & Scope |
| :--- | :---: | :--- |
| `scripts/verify_env.py` | `0` | `CODEMIND AI Phase 0 verification PASSED.` (`20` dirs, `29` files) |
| `ruff check .` | `0` | `All checks passed!` across all packages, apps, scripts, and tests |
| `mypy` (`apps/*`, `packages/*`) | `0` | `Success: no issues found in 111 source files` |
| `pytest tests -v` | `0` (post 1-line assertion update) | Initial full run: `124 passed, 1 failed, 1 skipped, 17 warnings in 133.93s` (`test_docs_history_and_ci_config_cannot_confirm_runtime_false_premise` asserted `"non-implementation documentation/history"` vs frozen `"non-implementation docs/history"`); assertion updated without touching frozen `B5`, re-verified **`8/8` passed in `4.36s`** (**total `125/125` passing, `1` skipped live-infra test**) |
| `node --test tests/unit/test_shared_zod_schemas.mjs` | `0` | `4/4 passed` (`2569 ms`) |
| `pnpm run typecheck:web` | `0` | `tsc --noEmit` across `@codemind/shared`, `@codemind/ui`, `@codemind/web` |
| `pnpm audit --prod --audit-level=high` / `pnpm audit` | `0` / `0` | `No known vulnerabilities found` (both) |
| `KI-013` live PyPI/OSV recheck (`2027-01-02`) | `0` | `orjson==3.13.0` (`pypi_latest=3.13.0`, `8` OSV entries); `pillow==13.0.0` (`pypi_latest=13.0.0`, `1` OSV entry `GHSA-rr9w-vmjp-9cg9`) — unpatched; Option 1 expires `2027-01-30` (NOT auto-renewed) |
| `scripts/evaluate_stage_11b11.py` (`B3`/`B4`/`B5`, `8` fresh repos, `80` prompts) | `0` | `B5` Abst. **`F1=1.0000` (`24/0/0/40`)**, Cov **`40/40`**, FP **`16/16`**, Meta **`7/8`**, `MRR=0.8600`, `R@1/3/6=0.800/0.900/0.975`, Cites **`166/166` (`0` redund.)**, Deps **`36/36`**, EPS **`4/8`** (`JS 4/4`, `Py lib 0/4`), peak tracemalloc `51.56 MB`, temp dir cleaned |
| `scripts/generate_stage_11b11_charts.py` | `0` | `20` files (`10` SVG + `10` PNG); `SHA256SUMS.txt` (`24` files, `5c1e8f69e831dab8b93d30056ae5dbc0b64d55d66eb511c414f886b69573a247`) |
| `B5` freeze & secret/protected-path scan | `0` | `B5_FREEZE_MATCH: 6/6`, `S11_EVIDENCE_MATCH: 24/24`, `PROTECTED_TOUCHED: []`, `SECRET_HITS: []`, `DIFF_CHECK=0` |

> **Deferred to Hosted Linux CI:** Heavy local `next build`, Playwright Chromium E2E, production smoke, responsive verification, and Windows portable build were not run locally because Windows free RAM measured **`85.2 MB`** (`FREE_RAM_MB=85.2`). Zero frontend files were modified. Full Linux CI verification runs automatically on the new Stage 11B.11 Pull Request.
>
> **Post-Evaluation `B5.1` CI Fix:** PR #5 Run `53259599698` caught a Playwright E2E regression on `"Which endpoints and database models exist in this repository?"` (`Job 164935757288`). Fixed narrowly in `B5.1` (`embeddings.py`, `copilot_agent.py`, `test_stage11b11_b5_copilot.py`) while keeping `B5_CONFIGURATION_MANIFEST.json` and `evidence/stage-11b11-2027-01-02/` completely untouched.

---

## Latest Run: Stage 11B.11.1 (Metric Correction, `B5.2`, Fresh 5-Repo Eval & Full Regression)

- **Date:** `2027-01-02` · **Branch:** `feat/stage-11b11-real-world-grounding` (base `ece8f477967e6af8b037b1cbf3878bced3f801bb`)
- **Host Resources:** `~437 MB` free RAM / `7,965 MB` total (sequential execution used)

| Check | Exit Code | Observed Result & Scope |
| :--- | :---: | :--- |
| `.venv\Scripts\python.exe scripts/verify_env.py` | `0` | `CODEMIND AI Phase 0 verification PASSED.` (`20` dirs, `29` files) |
| `.venv\Scripts\ruff.exe check .` | `0` | `All checks passed!` |
| `.venv\Scripts\mypy.exe apps/api/src apps/worker/src packages/analysis-core/src packages/language-adapters/src packages/ai-core/src` | `0` | `Success: no issues found in 111 source files` |
| `.venv\Scripts\pytest.exe tests -v` | `0` | **`139 passed, 1 skipped, 17 warnings in 168.91s`** (`1` skipped = `test_live_infra_postgres_celery.py`; `17` upstream `langsmith` warnings; incl. `13` new Stage 11B.11.1 tests across 4 files) |
| `node --test tests/unit/test_shared_zod_schemas.mjs` | `0` | **`4/4 passed`** (`712.68 ms`) |
| `pnpm audit --prod --audit-level=high` / `pnpm audit` | `0` / `0` | `No known vulnerabilities found` (both) |
| `pnpm run typecheck:web` | `0` | `tsc --noEmit` across `@codemind/shared`, `@codemind/ui`, `@codemind/web` |
| `pnpm run lint:web` | `0` | `No ESLint warnings or errors` (`next lint` deprecation notice for Next.js 16) |
| `scripts/evaluate_stage_11b11_1.py` (`B5`/`B5.1`/`B5.2`, `5` fresh repos, `50` unique prompts) | `0` | `B5_2_FREEZE_VERIFIED: 7/7`, `LEAKAGE_AUDIT: clean=True dups=0`, Abst. `15/2/0/23` (`P=0.8824, R=1.0000, F1=0.9375`), Cites `87/87` (`49/87` exp-file match, `17` `UNRELATED` all on `ambiguous`), Entrypoints `Top-1 = 5/5`, Runtime deps `8/8` (`F1=1.00`), PEP 735 `21/22` (`P=1.00, R=0.9545`, `0` promotions), Cold `95.33 / 696.71 ms`, **Warm `37.38 / 86.67 ms`** (`B5.1`: `177.82 / 1240.18 ms`); `scratch/stage11b11_1_rw_tmp` deleted |
| `B5.2` 400-chunk micro-benchmark (no `tracemalloc`) | `0` | `B5.1` rank `211.3 ms` / agent `329.9 ms`; `B5.2` cold rank `388.3 ms` / **warm rank `76.9 ms` (`2.75x`)**, cold agent `446.5 ms` / **warm agent `75.0 ms` (`4.40x`)**, switch miss `409.7 ms`, cache `entries=2, maxsize=32, hits=10, misses=2` |
| `KI-013` live PyPI/OSV recheck | `0` (network errors) | Earlier Stage 11B.11 check confirmed no fix (`orjson==3.13.0`, `pillow==13.0.0`); Stage 11B.11.1 retries hit `timed out` / `WinError 10051` / `getaddrinfo failed`. Owner Option 1 expiry `2027-01-30` preserved (NOT auto-renewed). |

> **Deferred to Hosted Linux CI (PR #5):** Local `pnpm run build:web`, Playwright Chromium E2E, production smoke, responsive UI verification, and portable Windows package verification were deferred because free physical RAM was `< 1 GB` (`~437 MB`). Full Linux CI verification runs automatically on PR #5 upon push.
