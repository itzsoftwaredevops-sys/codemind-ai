# CODEMIND AI — Known Issues & Limitations

## Active Limitations & Environmental Debt

1. **Docker, PostgreSQL (`pgvector`), and Redis Absent on Native Windows Host (`KI-001`):**
   - `docker` (`Docker Desktop`), WSL Linux distros, `psql`, and `redis-cli` are not installed on the local Windows workstation; local dev runs use SQLite + `JOB_DISPATCH_MODE=inline`.
   - **Verified Mitigation:** Live `PostgreSQL 16 + pgvector`, `Redis 7`, and Celery worker execution passed in GitHub Actions Run [`47128551348`](https://github.com/itzsoftwaredevops-sys/codemind-ai/actions/runs/47128551348) via [`tests/integration/test_live_infra_postgres_celery.py`](./tests/integration/test_live_infra_postgres_celery.py).

2. **External SMTP Email Delivery Not Yet Verified (`KI-003` — Local Implementation & Loopback Verified):**
   - Provider-independent transactional email service (`email_service.py` + `email_templates.py`, 4 branded HTML/text templates, `disabled`/`memory`/`file`/`smtp` transports with TLS/SSL, timeout, retries, idempotency) is now implemented and **verified locally** via in-process RFC-5321 loopback SMTP and `.eml` file capture (`tests/integration/test_email_workflows.py`, `2/2` passed).
   - **Remaining Gap:** Real **external SMTP inbox delivery** remains **`NOT VERIFIED`** (`EXT-2`, `₦0` authorized budget, no external credentials configured). Dev token previews stay strictly gated (`APP_ENV` in `development`/`test` AND `DEV_EXPOSE_AUTH_TOKENS=true`).

3. **`semgrep` & `osv-scanner` Unavailable on Native Windows Host (`KI-005`):**
   - Neither native binary is installed on the local Windows host (`Semgrep` CLI targets Linux/macOS/WSL).
   - **Verified Mitigation:** `infrastructure/docker/worker.Dockerfile` installs `semgrep` (`1.188.0`) and `osv-scanner` (`2.7.1`) under non-root user `codemind`, verified against positive & clean negative control repos in CI Run [`47128551348`](https://github.com/itzsoftwaredevops-sys/codemind-ai/actions/runs/47128551348). Missing binaries transparently report `TOOL_UNAVAILABLE`.

4. **JS Production Dependencies Clean; Dev-Only Tooling Residuals (`KI-007` — RESOLVED for Production/Toolchain):**
   - **Resolved in Stage 11B.2:** Upgraded `zod` `3.25.76 -> 4.6.7`, clearing `GHSA-mrhx-c7xc-m3w5` (`High`).
   - **Resolved in Stage 11B.2.1 (`fc796e6`):** Pinned repository `packageManager` to **`pnpm@12.31.0`** (minimum fix `12.10.0`) and reconciled `pnpm-lock.yaml` using isolated `pnpm 12.31.0`, clearing `GHSA-jg5c-8mvg-5wph` / `CVE-2026-145650` (`Critical`). `pnpm audit --prod --json`: **`0 info, 0 low, 0 moderate, 0 high, 0 critical`** across `98` packages.
   - **Residual Dev-Only Advisories (Full `pnpm audit --json`):** `7` findings (`2 low, 4 moderate, 1 high, 0 critical`), **all** `dev: true` transitive ESLint packages inside `apps/web` (`minimatch 11.0.10`, `@isaacs/nonrecursive-glob-match 1.1.0`, `js-yaml 4.3.2`). None ship in production bundles. *(Note: the workstation's global `pnpm` remains `12.8.1` because Stage 11B.2.1 does not modify global tooling.)*

5. **Local `gcloud` & `docker` CLI Absence + Pending Cloud Provisioning (`KI-008`):**
   - Neither `gcloud` CLI nor `docker` Desktop is installed on the local Windows workstation, and billable Stage 11C GCP/Firebase resources have not yet been provisioned (**PAUSED BY OWNER, ₦0 authorized**). Deployment templates, `firebase.json`, `apphosting.yaml`, and staging scripts (`scripts/gcp/deploy_staging.sh`, `.github/workflows/deploy-gcp-staging.yml`) are prepared for execution via Cloud Shell or GitHub Actions WIF once authorized.

6. **Windows Native `NEXT_OUTPUT_STANDALONE=true` Symlink `EPERM` (`KI-009` — Portable Package Verified):**
   - Running `next build` with `NEXT_OUTPUT_STANDALONE=true` on Windows without Developer Mode/elevated symlink privileges logs `EPERM: operation not permitted, symlink` while tracing pnpm virtual stores.
   - **Stage 11B.2 Mitigation (Verified):** Added `outputFileTracingRoot` in `apps/web/next.config.ts` plus zero-symlink portable packager [`scripts/package_web_portable.mjs`](./scripts/package_web_portable.mjs) & [`scripts/verify_portable_web.mjs`](./scripts/verify_portable_web.mjs), verified passing in an isolated temp directory (`symlinkCount: 0`, HTTP `200` on all `12` runtime/proxy checks, zero `DEP0190`; see `docs/deployment/WINDOWS_PORTABLE_BUILD.md`).

7. **Python `langsmith` Upstream Deprecation Warnings (`KI-012` — Low / Upstream):**
   - `pytest` emits `17` `DeprecationWarning` messages from `.venv/Lib/site-packages/langsmith/_internal/_beta_decorator.py:92` (`asyncio.iscoroutinefunction` deprecated on Python `3.14.5`, slated for removal in Python `3.16`). First-party Alembic (`path_separator = os`) and Starlette `422` (`HTTP_422_UNPROCESSABLE_CONTENT`) warnings were eliminated (total Python warnings `39 -> 17`).

8. **Transitive Python Advisories With No Published Upstream Fix (`KI-013` — Monitored, Low/Medium Exposure):**
   - Isolated `pip-audit` (`107` PyPI packages evaluated; `0` direct runtime advisories, `0` dev QA advisories, `1` editable skipped) reported `9` entries (`5` distinct advisories) across `2` transitive packages, all with `fix_versions: []`:
     - `orjson==3.13.0` (transitive via `langgraph-checkpoint`/`langsmith`, `4` unique CVEs: `CVE-2026-111182`, `CVE-2026-111186`, `CVE-2026-111189`, `CVE-2026-120506`): API routes do not use `ORJSONResponse` directly.
     - `pillow==13.0.0` (transitive via `fpdf2`, `CVE-2026-137940` / `GHSA-rr9w-vmjp-9cg9`): `ImageMath` `INT32_MIN / -1` crash on crafted mode-`I` TIFF; CODEMIND AI generates PDFs strictly from internal text/tables and never processes untrusted TIFFs or calls `ImageMath`.
   - **Action:** Monitor upstream `orjson`, `langsmith`, and `pillow` releases for patched versions in a future dependency refresh.

---

## Resolved in Stage 11B.2 (Verified 2026-12-30)

- **`KI-007` (`zod` High Advisory `GHSA-mrhx-c7xc-m3w5`):** Upgraded to `zod 4.6.7`, migrated 12 `z.record(...)` calls, verified `4/4` schema tests and `typecheck:web`.
- **`KI-010` (ER Diagram Edge Label Spacing & Skip-Row Crossing):** Upgraded `er-diagram-flow.tsx` with `ErEntityNode`, `430×310` grid (`158px` channel), bordered label pills, and `ErSkipArcEdge` so non-adjacent same-row edges arc cleanly below/above intermediate cards (`sparse`/`medium`/`dense`/`mobile` verified).
- **`KI-011` (`7` ESLint `@next/next/no-img-element` Warnings):** Introduced `<BrandImage />` (`next/image` `unoptimized`), achieving `0` ESLint warnings and `0` errors with byte-exact SHA-256 identity preserved.
- **Landing Layout Shifts (`CLS = 0.099 -> 0.0012`):** Reserved hero header/summary/excerpt heights, balanced 2-line `lg:text-[52px]` headline, `items-start` grid alignment, and single-row `lg:flex-nowrap` step bar (`reducedMotionCls: 0.1125 -> 0.0012`).
- **Node `DEP0190` Warnings:** Eliminated `shell: true` with args arrays across `verify_prod_smoke.mjs`, `verify_responsive_ui.mjs`, `benchmark_web_vitals.mjs`, and `package_web_portable.mjs`.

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
