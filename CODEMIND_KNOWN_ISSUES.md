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
   - Neither `gcloud` CLI nor `docker` Desktop is installed on the local Windows workstation, and billable Stage 11C GCP/Firebase resources have not yet been provisioned (**PAUSED BY OWNER, ₦0 authorized**). Deployment templates, `firebase.json`, `apphosting.yaml`, and staging scripts (`scripts/gcp/deploy_staging.sh`, `.github/workflows/deploy-gcp-staging.yml`) are prepared for execution via Cloud Shell or GitHub Actions WIF once authorized.

6. **Windows `NEXT_OUTPUT_STANDALONE=true` Symlink `EPERM` (`KI-009`):**
   - Running `next build` with `NEXT_OUTPUT_STANDALONE=true` on Windows without Developer Mode/elevated symlink privileges logs `EPERM: operation not permitted, symlink` warnings while copying pnpm-linked packages into `.next/standalone`. `next.config.ts` therefore gates standalone output behind `NEXT_OUTPUT_STANDALONE === "true" || Boolean(process.env.FIREBASE_APP_HOSTING)`, keeping Linux container/App Hosting builds standalone while local Windows builds stay clean.

7. **Minor Visual Polish Note — ER Diagram Edge Label Spacing (`KI-010`):**
   - In `/analysis/[runId]/database` (`tmp/ux-evidence/after/database-1440x900.png`), the `"declared FK"` edge label sits slightly close to the `invoices` table box on a 3-column layout. Purely cosmetic; table view and inspector display full relationship details clearly.

8. **ESLint `@next/next/no-img-element` Warnings on Local Brand Assets (`KI-011`):**
   - `next lint` reports `7` warnings on intentional `<img>` tags for pre-optimized byte-exact local WebP brand assets (`icon.webp`, `logo.webp`, `cover-banner.webp`) to preserve SHA-256 identity without runtime image optimization overhead.

---

## Resolved in Local Redesign & Functional Parity Pass (Verified 2026-12-30)

- **Express Inline Callback Handler Name (`api_extractor.py`):** Fixed regex tail parsing so `(req, res) =>` emits `"<inline>"` instead of `"res"`.
- **Snapshot Diff Missing-Scanner Safety (`commit_diff.py`):** Findings owned by a scanner `EXECUTED` in base but missing/`TOOL_UNAVAILABLE`/`ERROR` in target now report as `unassessed_findings` (`INCOMPARABLE`), never `resolved_findings`.
- **Anonymous Unknown `/modules/[slug]` Redirect:** Switched unknown slugs to call Next.js `notFound()` directly instead of wrapping in `<AppShell>` (which redirected unauthenticated visitors to `/login`).
- **Cross-Account Query Cache Leak (`providers.tsx`):** Now calls `queryClient.clear()` on logout and user switch.
- **Responsive Overflows & Architecture MiniMap Overlap:** Fixed `audit.ts` node label width, `/` `320–390px` and Explorer `320–768px` horizontal overflows (`0` overflows across `320–1920px`), MiniMap overlap, and added `FitOnResize`.
- **Workspace Rename & Member Role Controls:** Added Workspace Settings rename/description form and inline member role `<Select>` in `/workspaces/[workspaceId]`.
- **Bounded Navigation Summary & Editorial PDF:** Added `GET /api/v1/workspaces/navigation-summary` (eliminating N×M fan-out) and upgraded `assessment_report.py` PDF to white-page editorial layout with page numbering and scope/limitation banner.

---

## Resolved in Phase 10 (Verified)

- **`P0-1` GitHub Connector Hardening (`8f9aafd`):** Added `validate_github_ref` path/traversal guard, `quote(..., safe="/")`, and `_validate_redirect_response` HTTPS domain allowlist.
- **`P0-2` / `P1-5` AI Provider Validation & Retries (`8f9aafd`):** Added `validate_model_name` allowlist across LLM providers and API config updates, plus shared HTTP `429`/`5xx` exponential backoff retries.
- **`P0-3` Idempotent Worker Retries & Stage Attribution (`8f9aafd`):** Added `_reset_run_artifacts`, `_start_stage_job`, `_mark_stage_failed`, and deferred archive unlinking across Celery retries.
- **`P1-3` / `P2-5` API Auth Rate Limiting & Error Envelope (`8f9aafd`):** Added `SlidingWindowRateLimiter` on `/register`, `/login`, `/password-reset/request` and global `unhandled_error_handler`.
- **`P1-4` Playwright Browser E2E Suite (`82ce6bf`, `KI-004` Resolved):** Implemented full-stack Chromium E2E suite (`tests/e2e/codemind.e2e.spec.ts`) verifying Workflows A–G against live FastAPI + Next.js, and fixed sidebar `overflow-y-auto` viewport clipping in `app-shell.tsx`.
- **`P2-2` / `P2-3` / `P2-4` Hygiene & Vector Pushdown (`8f9aafd`):** Resolved all `4` transitive `postcss` advisories via `pnpm-workspace.yaml` override, added `pgvector` `<=>` SQL distance pushdown in `ai_service.py`, and added `tryRefreshSession` retry to binary downloads (`downloadBlob`).
