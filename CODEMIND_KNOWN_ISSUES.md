# CODEMIND AI — Known Issues & Limitations

## Active Limitations & Environmental Debt

1. **Docker, PostgreSQL (`pgvector`), and Redis Absent on Native Windows Host (`KI-001`):**
   - `docker` (`Docker Desktop`), WSL Linux distros, `psql`, and `redis-cli` are not installed on the local Windows workstation; local dev runs use SQLite + `JOB_DISPATCH_MODE=inline`.
   - **Verified Mitigation:** Live `PostgreSQL 16 + pgvector`, `Redis 7`, and Celery worker execution passed in post-merge `main` GitHub Actions Run [`52977891620`](https://github.com/itzsoftwaredevops-sys/codemind-ai/actions/runs/52977891620) (`1 passed in 2.68s`) via [`tests/integration/test_live_infra_postgres_celery.py`](./tests/integration/test_live_infra_postgres_celery.py).

2. **External SMTP Email Delivery Not Yet Verified (`KI-003` — Local Implementation & Loopback Verified):**
   - Provider-independent transactional email service (`email_service.py` + `email_templates.py`, 4 branded HTML/text templates, `disabled`/`memory`/`file`/`smtp` transports with TLS/SSL, timeout, retries, idempotency) is now implemented and **verified locally** via in-process RFC-5321 loopback SMTP and `.eml` file capture (`tests/integration/test_email_workflows.py`, `2/2` passed).
   - **Remaining Gap:** Real **external SMTP inbox delivery** remains **`NOT VERIFIED`** (`EXT-2`, `₦0` authorized budget, no external credentials configured). Dev token previews stay strictly gated (`APP_ENV` in `development`/`test` AND `DEV_EXPOSE_AUTH_TOKENS=true`).

3. **`semgrep` & `osv-scanner` Unavailable on Native Windows Host (`KI-005`):**
   - Neither native binary is installed on the local Windows host (`Semgrep` CLI targets Linux/macOS/WSL).
   - **Verified Mitigation:** `infrastructure/docker/worker.Dockerfile` installs `semgrep` (`1.190.0`) and `osv-scanner` (`2.7.1`) under non-root user `codemind`, verified against positive & clean negative control repos in post-merge `main` CI Run [`52977891620`](https://github.com/itzsoftwaredevops-sys/codemind-ai/actions/runs/52977891620). Missing binaries transparently report `TOOL_UNAVAILABLE`.

4. **JS Dependency Advisories Fully Cleared; ESLint 9 Deprecation Noted (`KI-007` — RESOLVED):**
   - **Resolved in Stage 11B.2:** Upgraded `zod` `3.25.76 -> 4.6.7`, clearing `GHSA-mrhx-c7xc-m3w5` (`High`).
   - **Resolved in Stage 11B.2.1 (`fc796e6`):** Pinned repository `packageManager` to `pnpm@12.31.0`, clearing `GHSA-jg5c-8mvg-5wph` / `CVE-2026-145650` (`Critical`).
   - **Resolved in Stage 11B.3.1 (`main` `ecccc57`):** Added version-scoped overrides in `pnpm-workspace.yaml` (`minimatch@^11.0.0: ">=11.0.25"` -> `11.0.31`, `@isaacs/nonrecursive-glob-match@^1.1.0: ">=1.1.11"` -> `1.1.14`, `js-yaml@^4.0.0: ">=4.3.3 <5.0.0"` -> `4.3.3`, preserving `minimatch@3.1.5`). **Both `pnpm audit --prod --json` (`98` pkgs) and full `pnpm audit --json` (`449` pkgs) now exit `0` with `0/0/0/0/0`.**
   - **Informational Notice:** `pnpm 12.31.0` reports `eslint@9.39.5` is deprecated (non-security; address during a future Next.js 16 migration). *(Workstation global `pnpm` remains `12.8.1` outside repo scope.)*

5. **Local `gcloud` & `docker` CLI Absence + Pending Cloud Provisioning (`KI-008`):**
   - Neither `gcloud` CLI nor `docker` Desktop is installed on the local Windows workstation, and billable Stage 11C GCP/Firebase resources have not yet been provisioned (**PAUSED BY OWNER, ₦0 authorized**). Deployment templates, `firebase.json`, `apphosting.yaml`, and staging scripts (`scripts/gcp/deploy_staging.sh`, `.github/workflows/deploy-gcp-staging.yml`) are prepared for execution via Cloud Shell or GitHub Actions WIF once authorized.

6. **Windows Native `NEXT_OUTPUT_STANDALONE=true` Symlink `EPERM` (`KI-009` — Portable Package Verified):**
   - Running `next build` with `NEXT_OUTPUT_STANDALONE=true` on Windows without Developer Mode/elevated symlink privileges logs `EPERM: operation not permitted, symlink` while tracing pnpm virtual stores.
   - **Stage 11B.2 Mitigation (Verified):** Added `outputFileTracingRoot` in `apps/web/next.config.ts` plus zero-symlink portable packager [`scripts/package_web_portable.mjs`](./scripts/package_web_portable.mjs) & [`scripts/verify_portable_web.mjs`](./scripts/verify_portable_web.mjs), verified passing in an isolated temp directory (`symlinkCount: 0`, HTTP `200` on all `12` runtime/proxy checks, zero `DEP0190`; see `docs/deployment/WINDOWS_PORTABLE_BUILD.md`).

7. **Python `langsmith` Upstream Deprecation Warnings (`KI-012` — Low / Upstream):**
   - `pytest` emits `17` `DeprecationWarning` messages from `.venv/Lib/site-packages/langsmith/_internal/_beta_decorator.py:92` (`asyncio.iscoroutinefunction` deprecated on Python `3.14.5`, slated for removal in Python `3.16`). First-party Alembic (`path_separator = os`) and Starlette `422` (`HTTP_422_UNPROCESSABLE_CONTENT`) warnings were eliminated (total Python warnings `39 -> 17`).

8. **Transitive Python Advisories With No Published Upstream Fix (`KI-013` — OPEN, Temporarily Accepted / Actively Monitored):**
   - Isolated `pip-audit 2.10.1` (`107` evaluated) + direct `api.osv.dev` check on `packaging==26.4` (`0` advisories) accounted for all `108/108` non-editable packages (`0` direct runtime advisories, `0` dev QA advisories, `1` editable excluded). Reported `9` entries (`5` distinct advisories) across `2` transitive packages with no published PyPI fix as of `2026-12-31`:
     - `orjson==3.13.0` (transitive via `langgraph-checkpoint`/`langsmith`, `4` unique CVEs: `CVE-2026-111182`, `CVE-2026-111186`, `CVE-2026-111189`, `CVE-2026-120506`; `PYSEC-2026-4406` references upstream git commit `506b3fa44aee9c6e2eb09255270a7d40a5fd5e45`, no PyPI release `> 3.13.0`): API routes do not use `ORJSONResponse` directly.
     - `pillow==13.0.0` (transitive via `fpdf2`, `CVE-2026-137940` / `GHSA-rr9w-vmjp-9cg9`; `13.1.0` not yet on PyPI): `ImageMath` `INT32_MIN / -1` crash on crafted mode-`I` TIFF; CODEMIND AI generates PDFs strictly from internal text/tables and never processes untrusted TIFFs or calls `ImageMath`.
   - **Recorded Owner Disposition ([`docs/security/KI_013_RISK_DISPOSITION.md`](./docs/security/KI_013_RISK_DISPOSITION.md)):** Owner **Abdulganiyyu Mustapha Muhammad** recorded **Option 1 — Temporary Monitored Risk Acceptance** on **`2026-12-31`**, expiring **`2027-01-30`** (30 days unless renewed or resolved sooner). Scope is strictly academic submission, local development, and controlled private-beta preparation — **NOT** public production deployment or unrestricted onboarding. These findings remain **OPEN / NOT RESOLVED** and unsuppressed, with `tests/unit/test_dependency_safety_controls.py` active and a fresh dependency audit required before public launch. Live PyPI/OSV recheck on **`2027-01-02`** (Stage 11B.11) confirmed `orjson==3.13.0` (`pypi_latest=3.13.0`, `8` OSV entries) and `pillow==13.0.0` (`pypi_latest=13.0.0`, `1` OSV entry `GHSA-rr9w-vmjp-9cg9`) still have no published upstream patch (acceptance NOT auto-renewed). A later Stage 11B.11.1 retry on `2027-01-02` hit local network/DNS failures (`timed out` / `WinError 10051` / `getaddrinfo failed`), so no newer live upstream status could be confirmed locally.

9. **Authenticated GitHub / OAuth Integration Pending (`EXT-3b` — Public Unauthenticated Verified):**
   - Public unauthenticated GitHub REST metadata, commit pinning, `codeload.github.com` zipball import, and full 6-stage analysis + restart + reanalysis are **live verified** (`EXT-3a` `PASS`, `Backend-1` @ `36dbce05`, `258.09s`, `15/15` checks). Stage 11B.5.1 also resolved repeated-import repository duplication (`REPOSITORY_GITHUB_REANALYZED` reuse policy) and added `.part`-staged atomic zipball streaming with cancellation cleanup.
   - **Remaining Gap:** Authenticated private-repository REST (`GITHUB_TOKEN`) and GitHub App / OAuth authorization remain **`BLOCKED`** (`EXT-3b` — no token configured, OAuth/App unimplemented).

10. **Custom Express Router Variable Names Missed (`KI-014` — RESOLVED in Stage 11B.7):**
    - Replaced single-file regex in `api_extractor.py` with a two-pass repo-aware Express extractor supporting ESM/TS & CommonJS router aliases (`shipmentRouter = express.Router()`, `Router()`), nested `use()` mount prefixes, and auth middleware hints while rejecting unrelated clients (`axios`/`cache`). Diagnostic `api_endpoints` `3/0/2` -> `5/0/0` (`F1=1.0000`); untouched `microgrid` `3/0/0` (`F1=1.0000`, `0` FP).

11. **`LOCAL_EXTRACTIVE` Abstention, False Premise, Decorators & Metadata (`KI-015` — Core & Residual Fixes Verified in Stage 11B.9 `B4`; Minor Generalization Edges Open):**
    - **Resolved in Stage 11B.8 (`B2`) & Stage 11B.9 (`B4`):** Eligibility gating, repo-name filtering, light stemming, corpus IDF, secondary filtering, same-file dedup, concept-level entity-anchored false-premise abstention (`C1`), Python AST decorator + module-preamble chunking (`C2`), and deterministic `REPO_METADATA` listing (`C3`). On `8` fresh untouched `S9` repos (`80` prompts): Abstention F1 jumped `0.2162` (`B0`) -> `0.5661` (`B1`) -> `0.5818` (`B2`) -> **`0.8889` (`B4`)**; false-premise rejection `0/16 -> 1/16 ->` **`13/16`**; decorators `2/3 ->` **`3/3`**; metadata `1/8 ->` **`6/8`**; coverage `0.8367 ->` **`0.9184`**; overlapping redundancy **`0`**.
    - **Remaining Minor Edges on `S9` (Documented, Not Patched Post-Freeze):** `3/16` entity-anchored false-premise prompts matched `>=2` concepts (all still flagged `PARTIAL_EVIDENCE`: `S9-DR-07`, `S9-DR-08`, `S9-PL-07`); `2/8` metadata phrasings missed `_REPO_LISTING_PHRASE_RE` (`S9-DR-04`, `S9-CP-05`); `2/9` partial prompts with `1` matching symbol triggered conservative abstention (`S9-TA-09`, `S9-PL-09`).
    - **Stage 11B.10 Real-World Generalization Findings (5 Verified-MIT Legacy Repos, Frozen `B4`):** (a) On larger real-world codebases (`139`–`358` chunks), abstention recall dropped from synthetic `S9` `0.9032` to **`0.3000`** (`TP=3, FP=0, FN=7, TN=12`, `P=1.0000`, `F1=0.4615`) because generic English words (`process`, `validate`, `sync`, `configure`, `records`, `query`, `stores`) matched docs/tests alongside real entities (`6/7` missed cases still flagged `PARTIAL_EVIDENCE`; worst case `RW-ES-04`); (b) `dependency_analyzer.py` does not yet parse `Pipfile`/`Pipfile.lock` (`flask-realworld` returned `0` deps); (c) metadata citation picker selected dotfiles/examples alphabetically (`RW-MB-03`, `RW-PK-02`) before `app/__init__.py` / `packages/polka/index.js`.
    - **Stage 11B.11 Real-World Remediation (`B5` Frozen, `555e4ef5`):** Resolved all 3 root causes above: (a) on `8` fresh permissive-license public repos (`80` prompts, `64` core binary), `B5` lifted abstention F1 `0.5455 (B4) ->` **`1.0000`** (`24/0/0/40`), false-premise rejection `2/16 ->` **`16/16`**, coverage **`40/40`**, metadata `4/8 ->` **`7/8`**, `MRR=0.8600`, `0` redundant citations (`RW11-MG-09` partial abstained conservatively; legacy proxy metric deprecated in Stage 11B.11.1 — semantic claim support `NOT_EVALUATED`, `0` human raters); (b) `flask-realworld` (consumed diagnostic) `0 -> 45` deps; `S11` direct runtime deps **`36/36`** (`P=R=F1=1.0`, **open gap in S11:** PEP 735 `[dependency-groups]` in `pyproject.toml`); (c) JS entrypoints **`4/4`**, **open gap in S11:** importable Python libraries (`0/4` top-3).
    - **Stage 11B.11.1 Fresh Independent Evaluation (`B5.2` Frozen, `33c35063...`):** Retracted S11 `0/166` proxy claim metric (semantic status = `NOT_EVALUATED`); fixed Python library entrypoints (`Top-1 = 5/5`, incl. list-form `[tool.setuptools].packages`) and added PEP 735 parsing (`21/22`, `0` promotions). **Open residual items:** (a) `2` entrypoint phrasing false-positive abstentions (`ms-04`, `cp-04`: `P=0.8824, R=1.0000, F1=0.9375`); (b) `1` cross-group PEP 735 dedup omission (`markupsafe` `typing:pytest`); (c) `4/5` conservative abstentions on compound partial prompts and `4/5` `SUFFICIENT_EVIDENCE` on subjective `ambiguous` prompts; (d) `0` independent human semantic raters (`STAGE_11B_11_1_FRESH_CLAIM_REVIEW_WORKSHEET.csv` blank, `3` prose claims `NOT_EVALUATED`).

12. **Overlapping Sliding-Window Duplicate Refactoring Cards (`KI-016` — RESOLVED in Stage 11B.7):**
    - Added `merge_duplication_blocks` in `metrics_analyzer.py` (invoked by `refactoring_engine.py` and `debt_analyzer.py`) merging overlapping, adjacent, and nested spans within the same file pair. Diagnostic `tariffCalc.ts` dropped **`11 -> 1` card**; untouched `microgrid` **`1` card**; disjoint blocks stay separate.

---

## Resolved in Stage 11B.5.1 (Verified 2026-12-31)

- **Duplicate GitHub Import Policy (`C1`):** Identical `(project_id, remote_url, default_branch)` imports now reuse the existing `Repository` record while preserving historical `AnalysisRun` rows (`REPOSITORY_GITHUB_REANALYZED`), keeping distinct branches and projects isolated.
- **Large Archive Streaming & `.part` Cleanup (`C2`):** `download_zipball` now streams to sibling `.part` with `download_timeout_seconds=90`, bounded transient `httpx.TransportError` retries (`max_retries=2`), optional `cancel_check`, atomic `replace()`, and guaranteed `.part` cleanup on error/overflow/cancellation.
- **Dependency API Verification Contract (`C3`):** Reconciled `scripts/verify_live_github.py` to canonical `DependenciesPayloadOut` keys (`declared_dependencies`, `nodes`, `edges`, `circular_dependencies`, `max_dependency_depth`, `coupling_hotspots`) with API contract regression tests.
- **Real OS Process Restart Persistence (`Phase D`):** Added `tests/integration/test_process_restart_persistence.py` verifying full persistence across two separate `uvicorn` OS processes (`PID #2 != PID #1`).
- **AI Insufficient-Evidence Abstention (`Phase E`):** Added `insufficient_evidence` guard preventing unrelated citation backfill and clarified `"Local Extractive (No LLM)"` prose/UI badges plus zero-citation notice.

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
