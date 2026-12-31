# Stage 11B.3 — Live Linux CI & Infrastructure Verification Evidence

- **Date Verified:** 2026-12-31
- **Repository:** `itzsoftwaredevops-sys/codemind-ai` (`PUBLIC`, standard zero-cost `ubuntu-latest` runners)
- **Pull Request:** [#1](https://github.com/itzsoftwaredevops-sys/codemind-ai/pull/1) (`OPEN`, unmerged, auto-merge disabled)
- **PR Feature Branch `HEAD`:** `0580b2d73c6183582a862608b1e1894ef12683ea` (tree `ec230b4d27f416babd05e7746fc656b45dcba5a2`)
- **Target Branch `main`:** `ec774bd972d32f1da3b472964636da5828e69eaa` (unchanged)
- **Actual CI-Tested Synthetic PR Merge Commit:** `8e1595fba2ceb255fb1ac4eb884a5056a06d5e39` (`Merge 0580b2d73c6183582a862608b1e1894ef12683ea into ec774bd972d32f1da3b472964636da5828e69eaa`)
- **Expenditure / Deployments:** **₦0** / Zero `deploy-gcp-staging.yml` runs

> **Scope Distinction:** All results below apply specifically to **PR #1 revision `0580b2d` (synthetic merge `8e1595f`)**. Local changes introduced subsequently in **Stage 11B.3.1** (JS dev-dependency overrides, `test_dependency_safety_controls.py`, and modernized GitHub Actions YAML) have **not** yet been pushed or executed on hosted Linux CI.

## 1. Workflow Runs & Job Matrix

| Workflow | Run ID | Job ID | Job Name | Conclusion | Duration | Key Verbatim Log Evidence |
| :--- | :---: | :---: | :--- | :---: | :---: | :--- |
| [`CODEMIND AI CI`](https://github.com/itzsoftwaredevops-sys/codemind-ai/actions/runs/52916232372) | `52916232372` | `163825314995` | `Frontend Typecheck, Lint & Build` | `SUCCESS` | `48s` | Node `22`, `+ pnpm 12.31.0`, `Lockfile passes supply-chain policies` (`2.7s`), `✔ No ESLint warnings or errors`, `next build` (`Compiled successfully in 9.4s`) |
| [`CODEMIND AI CI`](https://github.com/itzsoftwaredevops-sys/codemind-ai/actions/runs/52916232372) | `52916232372` | `163825315533` | `Backend Lint, Types & Tests` | `SUCCESS` | `59s` | Python `3.12`, `verify_env.py` passed, Ruff `All checks passed!`, mypy `109 source files`, **`81 passed, 1 skipped in 13.42s`** (`1` skip = live infra test scoped to Job `163825314419`), `docker compose config --quiet`, no `.env` |
| [`CODEMIND AI Infra & Scanner Verification`](https://github.com/itzsoftwaredevops-sys/codemind-ai/actions/runs/52916232371) | `52916232371` | `163825314419` | `PostgreSQL (pgvector), Redis & Celery Verification` | `SUCCESS` | `1m22s` | Ubuntu `26.04.1 LTS`, `pgvector/pgvector:pg16`, `redis:7-alpine`, `RUN_LIVE_INFRA_TESTS: 1`, Alembic `0001`→`0008`, `celery@ip-10-0-142-7: OK` / `pong`, **`1 passed in 2.46s`** (`0` skipped) |
| [`CODEMIND AI Infra & Scanner Verification`](https://github.com/itzsoftwaredevops-sys/codemind-ai/actions/runs/52916232371) | `52916232371` | `163825314691` | `Docker Worker & Real Semgrep/OSV Verification` | `SUCCESS` | `1m23s` | Built `infrastructure/docker/worker.Dockerfile`, executed `scripts/verify_live_scanners.py` (details below) |

## 2. Live Infrastructure Evidence (`163825314419`)

- **PostgreSQL 16 + `pgvector`:** `pgvector/pgvector:pg16` container passed health checks; `CREATE EXTENSION IF NOT EXISTS vector` succeeded; `alembic upgrade head` applied `0001_phase1` through `0008_phase8` cleanly.
- **Redis 7 + Celery:** `redis:7-alpine` brokered `CELERY_BROKER_URL: redis://localhost:6379/1`; background worker responded `-> celery@ip-10-0-142-7: OK` / `pong`.
- **Live Integration Test (`RUN_LIVE_INFRA_TESTS=1`):** `tests/integration/test_live_infra_postgres_celery.py` ran and passed **`1 passed in 2.46s`** (`0` skipped), verifying real async task execution, artifact persistence, `pg_extension = 'vector'`, `total_emb >= 2`, and SQL `<=>` cosine distance retrieval returning `auth_check.py`.

## 3. Real Security Scanner Evidence (`163825314691`)

Verbatim JSON output from `scripts/verify_live_scanners.py` inside the built `codemind-worker:ci` container:

```json
{
  "semgrep_version": "1.190.0",
  "osv_scanner_version": "osv-scanner version: 2.7.1",
  "semgrep_pos_coverage": "EXECUTED",
  "semgrep_pos_detail": "Semgrep completed with 1 normalized finding(s).",
  "semgrep_positive_findings": 1,
  "semgrep_negative_findings": 0,
  "osv_pos_coverage": "EXECUTED",
  "osv_pos_detail": "OSV-Scanner completed with 40 vulnerability finding(s).",
  "osv_positive_findings": 40,
  "osv_vulnerable_packages": ["certifi", "idna", "requests", "urllib3"],
  "osv_clean_coverage": "EXECUTED",
  "custom_rule_positive_findings": 2,
  "custom_rule_negative_findings": 0,
  "missing_binary_semgrep_status": "TOOL_UNAVAILABLE",
  "missing_binary_osv_status": "TOOL_UNAVAILABLE"
}
```

## 4. Functional Matrix Closure Basis

- **`F10-b` (`BLOCKED` → `PASS`):** Live Linux `Semgrep 1.190.0` + `OSV-Scanner 2.7.1` + `CUSTOM_RULE` + negative controls + `TOOL_UNAVAILABLE` verified in Run `52916232371`, Job `163825314691` (`0580b2d` / `8e1595f`).
- **`F14-c` (`BLOCKED` → `PASS`):** Live Linux `PostgreSQL 16 + pgvector`, `Redis 7`, Celery, Alembic `0001`–`0008`, and `test_live_infra_postgres_celery.py` (`1 passed, 0 skipped`) verified in Run `52916232371`, Job `163825314419` (`0580b2d` / `8e1595f`).
- **Kept `BLOCKED`:** `EXT-1` (cloud deployment), `EXT-2` (external SMTP), `EXT-3` (live GitHub API/OAuth), `EXT-4` (live external LLM providers).

## 5. Non-Blocking CI Annotations Observed

- GitHub Actions Node 20 deprecation warnings on `actions/checkout@v4`, `actions/setup-node@v4`, `actions/setup-python@v5`, and `pnpm/action-setup@v4` (addressed locally in Stage 11B.3.1 via `node24` SHA-pinned upgrades, pending fresh CI).
- Python `3.12` `[DEP0040]` `punycode` notice emitted by `actions/setup-python`.
