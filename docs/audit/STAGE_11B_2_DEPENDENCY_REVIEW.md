# Stage 11B.2 — Dependency & Security Advisory Review

- **Date:** 2026-12-30
- **Branch:** `feat/codemind-ui-functional-parity` (base `53e51b607c16ebe5fa37ea2acdee053adf141e16`)
- **Workstream:** `11B.2-A` (`KI-007` remediation)
- **Budget / Boundary:** ₦0 authorized; no global `pnpm` mutation performed.

## 1. Frontend Dependency Remediation (`zod` High Advisory — CLEARED)

| Package | Workspace Manifests | Before (Resolved) | After (Resolved) | Advisory | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `zod` | `packages/shared/package.json`, `apps/web/package.json` | `^3.24.2` (`3.25.76` in lockfile) | `^4.6.6` (`4.6.7` in `pnpm-lock.yaml`) | `GHSA-mrhx-c7xc-m3w5` (`High`, `zod < 4.6.6`) | **CLEARED** |

### Migration Changes
- Updated `"zod"` in `packages/shared/package.json` and `apps/web/package.json` from `"^3.24.2"` to `"^4.6.6"`.
- Migrated all `12` single-argument `z.record(valueSchema)` calls in `packages/shared/src/index.ts` to Zod v4's explicit two-argument signature `z.record(z.string(), valueSchema)`.
- Regenerated `pnpm-lock.yaml` reproducibly via `pnpm install` (no validation disabled, no advisory suppressed).

### Verification
- `node --test tests/unit/test_shared_zod_schemas.mjs` -> **`4/4` passed**, exit `0`:
  - `LoginInputSchema` valid email & required password
  - `RegisterInputSchema` length bounds, optional `invite_code`
  - `WorkspaceCreateInputSchema` & `ProjectCreateInputSchema` min/max & optional description
  - Nested record & UUID schemas under Zod v4
- `pnpm run typecheck:web` -> exit `0` across `@codemind/shared`, `@codemind/ui`, and `@codemind/web` (`strict: true`, `exactOptionalPropertyTypes: true`).
- `pnpm run build:web` -> exit `0` (`Next.js 15.5.29`, `37` routes).

## 2. Residual Production Audit Advisory (`pnpm` CLI — Owner Action Required)

Command executed: `pnpm audit --prod --json` (exit `1` due to 1 advisory).

| Metric | Count |
| :--- | :---: |
| `info` | `0` |
| `low` | `0` |
| `moderate` | `0` |
| `high` | **`0`** (`GHSA-mrhx-c7xc-m3w5` cleared) |
| `critical` | **`1`** (`GHSA-jg5c-8mvg-5wph`, non-runtime CLI tooling) |
| Production dependencies audited | `96` (`43` direct/transitive + `53` optional) |

### Residual Advisory Details
- **ID:** `GHSA-jg5c-8mvg-5wph` (id `1254464`)
- **Severity:** `critical` (`CWE-22`, `CWE-73`)
- **Module:** `pnpm` (`12.8.1`)
- **Path:** `packageManagerDependencies>pnpm` (global package manager CLI, **not** shipped in the Next.js runtime bundle or FastAPI API/worker image)
- **Title:** `pnpm v12 global-virtual-store escape: dependency manifest version path traversal writes files outside the store`
- **Vulnerable range:** `>=12.0.0 <12.10.0`
- **Patched range:** `>=12.10.0`
- **URL:** https://github.com/advisories/GHSA-jg5c-8mvg-5wph
- **Why left unresolved in Stage 11B.2:** Stage 11B.2 authorization prohibits modifying global `pnpm` installation/configuration on the developer workstation.
- **Recommended Owner Action (post-Stage 11B.2):** Upgrade local/CI `pnpm` to `>=12.10.0` (e.g., `npm install -g pnpm@12.10.0` or `pnpm self-update`) and pin `packageManager` in root `package.json` if desired.

## 3. Python Runtime Environment Check

- `pip check` -> `No broken requirements found.` (exit `0`).
- **Python CVE Scanner Limitation:** Neither `pip-audit` nor `safety` is installed in `.venv` on this Windows host, so a live Python PyPI advisory scan was **not** executed locally during Stage 11B.2 (no new Python packages were added in Stage 11B.2; only stdlib `smtplib`, `ssl`, `email`, `html`, `threading`, `json` were used).
- Key installed Python versions recorded: `Python 3.14.5`, `alembic 1.20.1`, `celery 5.7.0`, `cryptography 51.0.0`, `fastapi 0.165.0`, `fpdf2 2.9.0`, `httpx 0.29.0`, `langsmith 0.16.6`, `pydantic 2.14.4`, `pytest 9.2.0`, `redis 6.4.0`, `SQLAlchemy 2.1.9`, `starlette 1.10.0`, `uvicorn 0.55.0`.
