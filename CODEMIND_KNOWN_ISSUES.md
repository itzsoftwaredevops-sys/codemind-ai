# CODEMIND AI — Known Issues & Limitations

## Active Limitations & Environmental Debt

1. **Docker, PostgreSQL (`pgvector`), and Redis Absent on Native Windows Host (`KI-001`):**
   - `docker` (`Docker Desktop`), WSL Linux distros, `psql`, and `redis-cli` are not installed on the local Windows workstation; local dev runs use SQLite + `JOB_DISPATCH_MODE=inline`.
   - **Verified Mitigation:** Live `PostgreSQL 16 + pgvector`, `Redis 7`, and Celery worker execution passed in GitHub Actions Run [`47128551348`](https://github.com/itzsoftwaredevops-sys/codemind-ai/actions/runs/47128551348) via [`tests/integration/test_live_infra_postgres_celery.py`](./tests/integration/test_live_infra_postgres_celery.py).

2. **SMTP Email Delivery Not Configured (`KI-003`):**
   - Outbound SMTP/transactional email delivery is not wired yet.
   - **Mitigation:** Verification and password-reset tokens are SHA-256 hashed in `auth_tokens`. Dev token previews remain strictly gated (`APP_ENV` in `development`/`test` AND `DEV_EXPOSE_AUTH_TOKENS=true`), verified suppressed in `production`.

3. **`semgrep` & `osv-scanner` Unavailable on Native Windows Host (`KI-005`):**
   - Neither native binary is installed on the local Windows host (`Semgrep` CLI targets Linux/macOS/WSL).
   - **Verified Mitigation:** `infrastructure/docker/worker.Dockerfile` installs `semgrep` (`1.188.0`) and `osv-scanner` (`2.7.1`) under non-root user `codemind`, verified against positive & clean negative control repos in CI Run [`47128551348`](https://github.com/itzsoftwaredevops-sys/codemind-ai/actions/runs/47128551348). Missing binaries transparently report `TOOL_UNAVAILABLE`.

4. **Remaining Frontend Dependency Advisory (`KI-007`):**
   - `pnpm audit --prod` reports `1 high` vulnerability in `zod < 4.6.6` (`GHSA-mrhx-c7xc-m3w5`); `zod@^3.24.2` is retained until a planned `zod@4` migration across `@codemind/shared` and `@codemind/web`. Backend Pydantic constraints validate all input payloads independently.

5. **Local `gcloud` & `docker` CLI Absence + Pending Cloud Provisioning (`KI-008`):**
   - Neither `gcloud` CLI nor `docker` Desktop is installed on the local Windows workstation, and billable Stage 11C GCP/Firebase resources have not yet been provisioned (awaiting explicit owner authorization). Deployment templates, `firebase.json`, `apphosting.yaml`, and staging scripts (`scripts/gcp/deploy_staging.sh`, `.github/workflows/deploy-gcp-staging.yml`) are prepared for execution via Cloud Shell or GitHub Actions WIF once authorized.

---

## Resolved in Phase 10 (Verified)

- **`P0-1` GitHub Connector Hardening (`8f9aafd`):** Added `validate_github_ref` path/traversal guard, `quote(..., safe="/")`, and `_validate_redirect_response` HTTPS domain allowlist.
- **`P0-2` / `P1-5` AI Provider Validation & Retries (`8f9aafd`):** Added `validate_model_name` allowlist across LLM providers and API config updates, plus shared HTTP `429`/`5xx` exponential backoff retries.
- **`P0-3` Idempotent Worker Retries & Stage Attribution (`8f9aafd`):** Added `_reset_run_artifacts`, `_start_stage_job`, `_mark_stage_failed`, and deferred archive unlinking across Celery retries.
- **`P1-3` / `P2-5` API Auth Rate Limiting & Error Envelope (`8f9aafd`):** Added `SlidingWindowRateLimiter` on `/register`, `/login`, `/password-reset/request` and global `unhandled_error_handler`.
- **`P1-4` Playwright Browser E2E Suite (`82ce6bf`, `KI-004` Resolved):** Implemented full-stack Chromium E2E suite (`tests/e2e/codemind.e2e.spec.ts`) verifying Workflows A–G against live FastAPI + Next.js, and fixed sidebar `overflow-y-auto` viewport clipping in `app-shell.tsx`.
- **`P2-2` / `P2-3` / `P2-4` Hygiene & Vector Pushdown (`8f9aafd`):** Resolved all `4` transitive `postcss` advisories via `pnpm-workspace.yaml` override, added `pgvector` `<=>` SQL distance pushdown in `ai_service.py`, and added `tryRefreshSession` retry to binary downloads (`downloadBlob`).
