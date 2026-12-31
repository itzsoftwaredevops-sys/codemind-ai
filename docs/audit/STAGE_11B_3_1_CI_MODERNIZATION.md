# Stage 11B.3.1 — GitHub Actions Modernization & Coverage Expansion

- **Date:** 2026-12-31
- **Workstreams:** `E` (Action runtime modernization) & `F` (Safe zero-cost CI coverage)
- **Status:** **LOCAL YAML VALIDATED — PENDING FRESH HOSTED CI VERIFICATION** *(these workflow edits have NOT been pushed or executed on GitHub yet)*

## 1. Action Runtime Modernization (`node20` → `node24`, Immutable SHA Pins)

All four actions emitting Node 20 deprecation annotations in Stage 11B.3 Runs `52916232372` / `52916232371` were updated to their latest official **`node24`** releases, pinned to verified 40-character immutable commit SHAs with readable version comments:

| Action | Previous Tag | New Immutable Pin & Version | Verified Runtime |
| :--- | :---: | :--- | :---: |
| `actions/checkout` | `@v4` | `@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1` | `node24` |
| `actions/setup-python` | `@v5` | `@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0` | `node24` |
| `actions/setup-node` | `@v4` | `@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce # v7.2.0` | `node24` |
| `pnpm/action-setup` | `@v4` | `@73e46992e05b19abd31f2f3c20e0e7370d762115 # v6.1.1` | `node24` |

*(Application runtime versions remain unchanged: `python-version: "3.12"`, `node-version: "22"`, repo-pinned `pnpm@12.31.0`.)*

## 2. Hardening & Coverage Improvements

### `.github/workflows/ci.yml`
- Added top-level least-privilege `permissions: { contents: read }`.
- Added bounded `timeout-minutes` on every job (`backend-checks: 15`, `frontend-checks: 15`, `playwright-prod-smoke: 20`).
- Added local workflow YAML validation step inside `backend-checks`.
- Added `node --test tests/unit/test_shared_zod_schemas.mjs` inside `frontend-checks`.
- Added `pnpm audit --prod --audit-level=high` deterministic runtime gate + informational full audit output inside `frontend-checks`.
- Added dedicated **`playwright-prod-smoke`** job (`needs: [backend-checks, frontend-checks]`, `ubuntu-latest` zero-cost eligible) running production-mode `next start` + `e2e_api_server.py` with deterministic readiness loops (zero arbitrary sleep), `E2E_REUSE_SERVER=1 pnpm exec playwright test` (paired with `playwright.config.ts` `reuseExistingServer = !process.env.CI || process.env.E2E_REUSE_SERVER === "1"` so bundled Chromium stays active under `CI=true` while reusing the pre-started compiled production servers), and `node scripts/verify_prod_smoke.mjs`.
- Note: `tests/unit/test_brand_assets_integrity.py`, `tests/unit/test_public_sample_provenance.py`, `tests/unit/test_dependency_safety_controls.py`, and `tests/integration/test_email_workflows.py` already run automatically inside `backend-checks` (`pytest tests -v`).

### `.github/workflows/ci-infra-and-scanners.yml`
- Added top-level least-privilege `permissions: { contents: read }` and bounded `timeout-minutes` (`postgres-pgvector-celery: 15`, `docker-worker-scanners: 20`).
- Replaced arbitrary `sleep 4` after Celery worker launch with a deterministic `for i in $(seq 1 20)` `inspect ping --timeout 5` retry loop that dumps `/tmp/celery.log` on timeout.
- Preserved `pgvector/pgvector:pg16`, `redis:7-alpine`, Alembic `upgrade head`, `RUN_LIVE_INFRA_TESTS=1`, and hardened Docker `Semgrep`/`OSV-Scanner` verification unchanged.

### `.github/workflows/deploy-gcp-staging.yml`
- **Completely untouched.** Verified trigger list remains `['workflow_dispatch']` only — cannot run automatically on push or pull request.

### Platform Boundary (Windows-Only Checks)
- `scripts/verify_portable_web.mjs` (Windows non-admin symlink-free portable packager) remains a documented local Windows verification check rather than a Linux CI requirement.

## 3. Local Validation Result

Validated locally with Python `yaml.safe_load` + structural assertions:
- `FILE=.github/workflows/ci-infra-and-scanners.yml | triggers=['push', 'pull_request', 'workflow_dispatch'] | perms={'contents': 'read'}` (`15m`, `20m`, all SHAs 40-char hex)
- `FILE=.github/workflows/ci.yml | triggers=['push', 'pull_request'] | perms={'contents': 'read'}` (`15m`, `15m`, `20m`, all SHAs 40-char hex)
- `FILE=.github/workflows/deploy-gcp-staging.yml | triggers=['workflow_dispatch'] | perms={'contents': 'read', 'id-token': 'write'}`
- Result: **`WORKFLOW_VALIDATION_OK`** (exit `0`).
