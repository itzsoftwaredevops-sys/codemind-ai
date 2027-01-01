# CODEMIND AI — Changelog

All notable changes across development phases are documented in this file.

## [Unreleased — Stage 11B.5.1 Integration Reliability, Process Restart & Research Readiness] (`feat/stage-11b5-integration-verification`, PR pending merge)

### Added, Hardened & Verified (Zero Merge / Zero Deploy, ₦0 Authorized)
- **Preserved 6 Stage 11B.5 Commits:** `5e2b3a0`, `a36b9c8`, `eb9d9b3`, `c4798f9`, `3ff1272`, `de7364e`.
- **GitHub Import Reliability (`C1`–`C3`):** Reuse existing `Repository` record on identical `(project_id, remote_url, branch)` import while preserving historical `AnalysisRun`s (`REPOSITORY_GITHUB_REANALYZED`); keep different branches/projects isolated; added `.part`-staged atomic zipball streaming with `download_timeout_seconds=90`, bounded transport retries, `cancel_check` cleanup; reconciled `verify_live_github.py` to canonical `DependenciesPayloadOut` keys with contract regression tests.
- **Real OS Process Restart Persistence (`Phase D`):** Added `tests/integration/test_process_restart_persistence.py` spawning two distinct OS `uvicorn` processes (`PID #2 != PID #1`) verifying full persistence of repo, analysis, graphs, findings, reports, and multi-run history across clean shutdown/restart.
- **AI Abstention & Transparency (`Phase E`):** Added `insufficient_evidence` detection preventing unrelated citation backfill in `copilot_agent.py`; clarified `"Local Extractive (No LLM)"` prose & UI badge plus zero-citation notice in `copilot/page.tsx`.
- **Research Dataset & Rubric (`Phases F–G`):** Added `DATASET_REGISTRY.json` (`4` splits, `13` fields, zero leakage), `AI_REASONING_EVALUATION_RUBRIC.md` (`10` dimensions, `6` classes), blank `CITATION_REVIEW_WORKSHEET.csv`, and `GROUND_TRUTH_ANNOTATION_GUIDE.md` with automated schema tests.

## [Stage 11B.5 — External Integration Verification & Research Eval Prep] (`5e2b3a0`..`de7364e`)

### Added, Verified & Fixed (Local Uncommitted — Zero Push/Merge/Deploy, ₦0 Authorized)
- **Live Public GitHub Verification (`EXT-3a`):** Added `scripts/verify_live_github.py` & `tests/integration/test_github_connector_verification.py`; added bounded transient transport retry (`max_retries=2` on `httpx.TransportError`, `45s` timeout) to `GitHubConnector`; verified real public REST + `codeload.github.com` zipball + 6-stage pipeline + restart + reanalysis on `https://github.com/itzsoftwaredevops-sys/Backend-1` @ `36dbce05` (`258.09s`, `15/15` checks, `overall_status: "PASS"`). See `docs/audit/GITHUB_LIVE_INTEGRATION_REPORT.md`.
- **Opt-In Email & AI Harnesses (`EXT-2`, `EXT-4`):** Added `scripts/verify_external_smtp.py`, `scripts/verify_live_ai_provider.py`, `max_retries` propagation in `providers.py`/`copilot_agent.py`, honest `externalReady` & per-message `Local Grounded`/`External LLM` badges in `apps/web/src/app/analysis/[runId]/copilot/page.tsx`, `tests/unit/test_ai_provider_contracts.py`, `docs/audit/EXTERNAL_EMAIL_VERIFICATION_REPORT.md`, and `docs/audit/AI_PROVIDER_VERIFICATION_REPORT.md`.
- **Integration Audit & Research Eval Prep:** Added `docs/audit/STAGE_11B_5_INTEGRATION_AUDIT.md` (19 integrations + 20 capabilities), `docs/research/RESEARCH_EVALUATION_FRAMEWORK.md`, `RESEARCH_DATASET_PLAN.md`, `RESEARCH_METRICS_SPECIFICATION.md`, `scripts/run_research_evaluation.py` (with explicit undefined-denominator handling), and `tests/unit/test_research_evaluation_metrics.py`. Reconciled `docs/ux/FUNCTIONAL_MATRIX.md` (`46` original `42/4` -> `47` expanded `43 PASS / 4 BLOCKED`).

## [Merged — Stage 11B.3.1 & 11B.4] (`main` `ecccc5723230e5d91c8ab9f8df2f6edc87b14bde`, PR #1 Merged `2026-12-31`)

### Merged & Verified (Post-Merge `main` CI Runs `52977891623` & `52977891620` — `5/5` Green, `0` Annotations, ₦0)
- **PR #1 Linux CI Evidence Reconciled (`docs/audit/STAGE_11B_3_CI_EVIDENCE.md`):** Recorded verbatim Stage 11B.3 Runs `52916232372` & `52916232371` (`0580b2d` / synthetic merge `8e1595f`): closed `F10-b` (`Semgrep 1.190.0` + `OSV-Scanner 2.7.1`) and `F14-c` (`PostgreSQL 16 + pgvector`, `Redis 7`, Celery, `1 passed, 0 skipped`) in `docs/ux/FUNCTIONAL_MATRIX.md` (**`46` rows: `42 PASS`, `4 BLOCKED`**).
- **JS Dev-Only Advisories Cleared (`KI-007`):** Added version-scoped overrides in `pnpm-workspace.yaml` (`minimatch@^11.0.0: ">=11.0.25"` -> `11.0.31`, `@isaacs/nonrecursive-glob-match@^1.1.0: ">=1.1.11"` -> `1.1.14`, `js-yaml@^4.0.0: ">=4.3.3 <5.0.0"` -> `4.3.3`, preserving `minimatch@3.1.5`). Both `pnpm audit --prod --json` and full `pnpm audit --json` now exit `0` with **`0/0/0/0/0`**.
- **Python `108/108` Audit & `KI-013` Option 1 Disposition:** Demonstrated `packaging==26.4` omission inside `pip-audit 2.10.1` (`audit_venv_packaging==26.4`), verified `packaging==26.4` directly via `api.osv.dev` (`0` advisories), confirmed `orjson==3.13.0` & `pillow==13.0.0` remain latest on PyPI with no published fix yet, added `tests/unit/test_dependency_safety_controls.py`, and recorded Owner Abdulganiyyu Mustapha Muhammad's **Option 1 — Temporary Monitored Risk Acceptance** (`2026-12-31`, expires `2027-01-30`, academic/local/controlled private-beta scope only; `KI-013` remains open & monitored) in `docs/security/KI_013_RISK_DISPOSITION.md`.
- **GitHub Actions Modernization (`docs/audit/STAGE_11B_3_1_CI_MODERNIZATION.md`):** Pinned all actions in `ci.yml` and `ci-infra-and-scanners.yml` to immutable `node24` commit SHAs (`v7.0.1`, `v7.1.0`, `v7.2.0`, `v6.1.1`), added least-privilege `permissions: { contents: read }`, bounded timeouts, Zod + `pnpm audit --prod` gates, `playwright-prod-smoke` Linux job (with `E2E_REUSE_SERVER=1` guard in `playwright.config.ts`), and deterministic Celery ping loop (`deploy-gcp-staging.yml` untouched).

## [Unreleased — Stage 11B.2.1 Preservation, `pnpm@12.31.0` & Audits] (`feat/codemind-ui-functional-parity`, local commits over `53e51b6`)

### Preserved, Secured & Verified (Local Only — Zero Push/PR/Deploy, ₦0 Authorized)
- **Preserved 7 Logical Stage 11B.2 Commits:** `d8982f6` (`fix(deps)`), `34538ef` (`fix(build)`), `ce8ef4e` (`feat(auth)`), `a3eb0f8` (`fix(ui)` — ordered before `perf(web)` so `BrandImage` exists before import), `42e8487` (`perf(web)`), `8258e30` (`chore(quality)`), `c6c50eb` (`test(docs)`).
- **Patched Package Manager Pin (`fc796e6`):** Updated root `package.json` `packageManager` from `pnpm@12.8.1` -> `pnpm@12.31.0`, updated `README.md`, and reconciled `pnpm-lock.yaml` (`81`/`62` diff lines — strictly `@pnpm/exe.*` / `packageManagerDependencies`). Cleared `GHSA-jg5c-8mvg-5wph` / `CVE-2026-145650`: `pnpm audit --prod --json` is now **`0/0/0/0/0`**.
- **Isolated Python Audit & Full Matrix:** Ran isolated `pip-audit` (`107` evaluated packages; `0` direct runtime, `0` dev QA, `5` distinct transitive CVEs with `fix_versions: []` recorded as `KI-013`). Reconciled `docs/ux/FUNCTIONAL_MATRIX.md` to `46` rows (`40 PASS`, `6 BLOCKED`, adding `EXT-3` live GitHub and `EXT-4` live LLM APIs). Re-verified all `19` checks incl. **`4/4` Playwright E2E (`1.3m`)** on production build.
- **Stage 11B.3 Readiness:** Documented CI/CD workflow audit and proposed PR plan in `docs/audit/STAGE_11B_2_1_CLOSURE_REPORT.md` (zero remote operations performed).

## [Unreleased — Stage 11B.2 Local Remediation & Verification] (`feat/codemind-ui-functional-parity`, unstaged over `53e51b6`)

### Changed, Added & Fixed (Local Only — Zero Staging/Commits/Push/Deploy, ₦0 Authorized)
- **Dependency Remediation (`KI-007`):** Upgraded `zod` `^3.24.2` (`3.25.76`) -> `^4.6.6` (`4.6.7`) in `packages/shared/package.json` & `apps/web/package.json`, migrated 12 `z.record(...)` calls in `packages/shared/src/index.ts`, added `tests/unit/test_shared_zod_schemas.mjs` (`4/4` pass), and cleared `GHSA-mrhx-c7xc-m3w5` (`pnpm audit --prod --json`: `0` high/moderate/low/info; residual global CLI `pnpm 12.8.1` `GHSA-jg5c-8mvg-5wph` documented in `docs/audit/STAGE_11B_2_DEPENDENCY_REVIEW.md`).
- **Windows Portable Production Package (`KI-009`):** Added `outputFileTracingRoot` in `apps/web/next.config.ts`, `scripts/package_web_portable.mjs` (`resolved-closure-copy`, zero `shell: true`), and `scripts/verify_portable_web.mjs` (`symlinkCount: 0`, isolated OS temp dir HTTP `200` verification).
- **Transactional Email & Local SMTP (`KI-003`):** Added `EMAIL_*`/`SMTP_*` env settings, `email_templates.py` (4 branded HTML/text templates), and `email_service.py` (`disabled`, `memory`, `file`, `smtp` with TLS/SSL, timeout, retry, idempotency); wired into `auth_service.py`, `workspace_service.py`, and `/forgot-password` `?token=` prefill; verified locally via `tests/integration/test_email_workflows.py` (external SMTP delivery remains `NOT VERIFIED`).
- **Performance & Layout Stability:** Added `scripts/benchmark_web_vitals.mjs` (5 cold desktop + 5 cold mobile runs, shift attribution); fixed font-swap wrap shifts in `page.tsx` (`items-start`, `lg:text-[52px]`, `lg:min-h-[116px]`, `min-h-[78px]`) and `public-hero-trace.tsx` (single-row `lg:flex-nowrap` step bar, reserved heights), cutting Desktop CLS `0.099 -> 0.0012` (`-98.8%`) and Reduced-Motion CLS `0.1125 -> 0.0012` (`-98.9%`).
- **ER Diagram & Brand Lint Polish (`KI-010`, `KI-011`):** Refined `er-diagram-flow.tsx` with `ErEntityNode`, `430×310` grid spacing, bordered pill labels, and custom `ErSkipArcEdge` so non-adjacent same-row edges route cleanly beneath intermediate cards; introduced `<BrandImage />` (`next/image` `unoptimized`) across 7 brand marks, achieving `0` ESLint warnings and `0` errors while preserving byte-exact WebP SHA-256 digests.
- **Deprecation Cleanup:** Added `path_separator = os` in `apps/api/alembic.ini`, migrated Starlette `HTTP_422_UNPROCESSABLE_ENTITY` -> `HTTP_422_UNPROCESSABLE_CONTENT`, and removed `shell: true` (`DEP0190`) from `verify_prod_smoke.mjs`, `verify_responsive_ui.mjs`, `benchmark_web_vitals.mjs`, and `package_web_portable.mjs` (Python warnings `39 -> 17`, all remaining upstream `langsmith`).

## [Unreleased — Local Cinematic Redesign & Functional Parity] (`feat/codemind-ui-functional-parity`, 4 local commits)

### Added, Fixed & Verified (Local Only — Deployment PAUSED, ₦0 Authorized)
- **Design System, Local Fonts & Byte-Exact Brand Assets:** Centralized champagne-gold dark editorial tokens across `globals.css`, `tailwind.config.ts`, `layout.tsx`, and `packages/ui/src/index.tsx`; bundled `@fontsource/inter` and `@fontsource/jetbrains-mono` locally; extracted byte-exact original WebP brand assets (`apps/web/public/brand/originals/` + lowercase runtime copies) and derived `icon-16/32/48/192.png`, `apple-touch-icon.png`, and `favicon.ico` (SHA-256 verified).
- **Verified Public Sample & Cinematic Landing Page:** Added `tests/fixtures/public_sample_repo/`, `scripts/generate_public_sample.py`, `apps/web/src/data/public-sample.json`, and `public-hero-trace.tsx` (native SVG `pathLength` reveal, 5-step selector, replay, accessible list toggle, mobile vertical single-pair story, reduced-motion immediate rest).
- **Navigation, Pickers, Explorer & Core Screens:** Added `auth-layout.tsx` (pure-black logo stage), `code-evidence-link.tsx`, `command-palette.tsx` (`Ctrl+K`), `module-run-picker.tsx`, `dependency-flow.tsx`, and `not-found.tsx`. Replaced `/modules/[slug]` placeholder with bookmark redirects and `notFound()` for unknown slugs (fixing anonymous redirect bug). Added Workspace Settings rename/description form, inline member role `<Select>`, Explorer line-numbered highlighting + jump-to-line + wrap + copy + return link, Architecture `Map | Modules | Relationships` tabs + `FitOnResize` mobile centering, and `Compare` `Swap direction`.
- **Backend Repairs & Accuracy:** Exposed `invite_only_registration` on `GET /api/v1/capabilities`; added bounded `GET /api/v1/workspaces/navigation-summary`; updated `commit_diff.py` & `reporting_service.py` to classify missing/unavailable scanners as `unassessed_findings` (`INCOMPARABLE`) instead of resolved; fixed Express inline arrow callback `handler_name` (`"res"` -> `"<inline>"`) in `api_extractor.py`; upgraded `assessment_report.py` PDF to white-page editorial layout with page numbers & scope/limitation banner (`new_x="LMARGIN", new_y="NEXT"`); cleared full TanStack Query cache on logout/user switch (`providers.tsx`).
- **Tests, Reproducible Scripts & Docs:** Added `test_public_sample_provenance.py`, `test_phase11_reporting_and_diff.py`, `test_brand_assets_integrity.py`, and `test_functional_parity_api.py`; promoted sanitized cross-platform `scripts/verify_prod_smoke.mjs` and `scripts/verify_responsive_ui.mjs` (parameterized `scripts/e2e_api_server.py` with `E2E_API_PORT`/`E2E_WEB_PORT`); expanded `tests/e2e/codemind.e2e.spec.ts` (`4/4` passing); captured before/after production screenshots & metrics (`0` overflows `320px–1920px`, `LCP = 796 ms`, `CLS = 0`); produced `docs/ux/ROUTES.md`, `docs/ux/FUNCTIONAL_MATRIX.md`, `docs/ux/REFINEMENT_REPORT.md`, and `docs/ux/CANDIDATE_MANIFEST.md`.

## [Unreleased — Phase 11 Stage 11A–11B] (Cloud Deployment Prep & Private Beta Readiness)

### Added & Updated
- **Stage 11A — Cloud Infrastructure & Deployment Assessment (`docs/deployment/PHASE11_DEPLOYMENT_ASSESSMENT.md`):**
  - Audited local deployment tooling (`git`, `firebase`, `node`, `pnpm`, `python`, `gcloud`/`docker` absence), Firebase App Hosting `europe-west4` monorepo requirements, Cloud Run Service vs Worker Pool architecture, cost breakdown, and provisioning stop-gate.
- **Stage 11B — Pluggable Storage, Cloud Run Hardening, App Hosting & Private Beta Gate:**
  - Added `packages/analysis-core/src/analysis_core/ingestion/storage.py` (`ObjectStorageBackend`, `LocalStorageBackend`, `GCSStorageBackend`, `build_storage_backend`) wired into `repository_service.py`, `ingestion_pipeline.py`, and `tasks.py`, supporting `STORAGE_BACKEND=local|gcs` across stateless API & worker containers.
  - Added `GET /api/v1/ready` readiness check, Cloud Logging `JsonLogFormatter` (`APP_LOG_FORMAT=json`), `COOKIE_DOMAIN` / `COOKIE_SAMESITE` config, and constant-time `INVITE_ONLY_REGISTRATION` / `BETA_INVITE_CODES` / `BETA_ALLOWED_EMAILS` registration gate.
  - Added Next.js `output: "standalone"`, same-origin `/api/v1/[...path]` App Router proxy, root `firebase.json` & `apphosting.yaml`, optional Private Beta invite input in `@codemind/shared` & `/register`, and Cloud Run `$PORT` / `SKIP_MIGRATIONS_ON_BOOT` support in `infrastructure/docker/api.Dockerfile`.
  - Added manual WIF workflow [`.github/workflows/deploy-gcp-staging.yml`](./.github/workflows/deploy-gcp-staging.yml), [`scripts/gcp/deploy_staging.sh`](./scripts/gcp/deploy_staging.sh), deployment runbooks under `docs/deployment/`, and [`docs/security/PRIVATE_BETA_SECURITY_CHECKLIST.md`](./docs/security/PRIVATE_BETA_SECURITY_CHECKLIST.md).
  - Added unit & integration coverage in `tests/unit/test_phase11_storage.py` and `tests/integration/test_phase11_deployment_readiness.py`.

## [1.0.0-rc.1] — 2026-12-03 (Phase 10: Production Hardening, Verification & Release Candidate)

### Added & Updated
- **Workstream 10.1 & 10.2 — Audit & Documentation Reconciliation (`e37e279`):**
  - Completed feature-by-feature codebase audit (`docs/audit/PHASE10_CODEBASE_AUDIT.md`) and replaced stale `README.md`, reconciled roadmaps, `CODEMIND_KNOWN_ISSUES.md`, and living docs.
- **Workstreams 10.6 & 10.7 — Security & Worker Hardening (`8f9aafd`, `docs/audit/PHASE10_SECURITY_ASSESSMENT.md`):**
  - Added `validate_github_ref`, URL encoding, and redirect host allowlisting in `GitHubConnector`.
  - Added strict `validate_model_name` allowlist across `GeminiProvider`/`ClaudeProvider`/`OpenAIProvider`/API config and shared HTTP `429`/`5xx` exponential backoff retries.
  - Added idempotent run artifact cleanup (`_reset_run_artifacts`), per-stage job failure attribution (`_mark_stage_failed`), and safe archive cleanup across Celery retries.
  - Added `SlidingWindowRateLimiter` on `/register`, `/login`, `/password-reset/request`, global `unhandled_error_handler`, `pgvector` `<=>` SQL cosine pushdown in `ai_service.py`, `401` refresh retry in `downloadBlob`, non-root Docker users, service `healthcheck` directives, `Semgrep`/`OSV-Scanner` installs in `worker.Dockerfile`, and `postcss >= 8.5.23` override clearing all 4 `postcss` advisories.
- **Workstream 10.5 — Real-Stack Playwright Browser E2E (`82ce6bf`):**
  - Implemented `playwright.config.ts`, `scripts/e2e_api_server.py`, and `tests/e2e/codemind.e2e.spec.ts` covering Authentication (`A`), Workspaces/Projects/ZIP+GitHub/Analysis/Copilot/Reports+PDF+MD Downloads/Compare (`B-F`), and Cross-Tenant Isolation (`G`) in Chromium, plus fixed sidebar viewport overflow in `app-shell.tsx`.
- **Workstreams 10.3, 10.4, 10.8 & 10.9 — Scale Performance, Scanner Verification & Ops Kit:**
  - Built `scripts/run_scale_benchmarks.py` measuring `100`, `1,000`, and `5,000`-file synthetic multi-language repos (`docs/research/evidence/PHASE10_PERFORMANCE_RESULTS.md`) and optimized `index_repository` (`os.scandir` + single-pass `_inspect_file`, cutting `Small` runtime by `39%` and `Medium` by `29%`).
  - Added `infrastructure/nginx/codemind.conf`, `scripts/backup_postgres.sh`, `scripts/restore_postgres.sh`, `docs/audit/SECURITY_SCANNER_VERIFICATION.md`, `tests/integration/test_live_infra_postgres_celery.py`, `scripts/verify_live_scanners.py`, and `.github/workflows/ci-infra-and-scanners.yml`.

## [1.0.0-phase9] — 2026-12-03 (Phase 9: Research Evaluation & Production Readiness)

### Added
- **Benchmark Corpus & Empirical Evaluation (`tests/benchmarks/`, `scripts/run_benchmarks.py`, `docs/research/`):**
  - Created three labeled ground-truth repositories (`py_fastapi_service`, `ts_express_prisma`, `js_mixed_controls`) covering architecture edges, FastAPI/Express endpoints, SQLAlchemy/Prisma relationships, seeded `CUSTOM_RULE` CWE patterns, clean negative controls, and Copilot queries.
  - Built reproducible evaluation script `scripts/run_benchmarks.py` emitting `docs/research/evidence/benchmark_results_phase9.json` and documented results honestly in `docs/research/PHASE9_EVALUATION_REPORT.md` and `CODEMIND_RESEARCH_LOG.md`.
- **Production Hardening & Deployment Docs (`infrastructure/docker/*`, `docs/development/PRODUCTION_DEPLOYMENT.md`):**
  - Updated `api.Dockerfile` and `worker.Dockerfile` to install `packages/ai-core` in container builds and updated `/api/v1/health` (`phase: "phase9"`).
  - Documented production TLS, cookie, encryption key, AI egress opt-in, PostgreSQL `pgvector`, and Celery worker checklist.
- **Tests:** Added `tests/integration/test_phase9_security_and_benchmarks.py` verifying empirical RQ1–RQ3 accuracy/grounding thresholds and `APP_ENV=production` token exposure suppression.

## [0.9.0-phase8] — 2026-12-03 (Phase 8: Reporting & Collaboration)

### Added
- **Reporting & Snapshot Diff Core (`packages/analysis-core/src/analysis_core/reporting`):**
  - Implemented 13-section engineering assessment builder (`build_assessment_report_data`), structured Markdown generator (`render_assessment_markdown`), and Latin-1-safe multi-page PDF generator (`render_assessment_pdf_bytes`) powered by `fpdf2`.
  - Implemented `compare_analysis_snapshots` comparing file SHAs, complexity/maintainability/duplication deltas, API/entity deltas, dependency deltas, and security finding fingerprints.
- **Database, Worker, Collaboration & REST API (`apps/api`, `apps/worker`):**
  - Alembic migration `0008_phase8_reports.py` adding `reports`, completing all 30 schema entities, plus worker `REPORT` pipeline stage auto-generating executive WEB report snapshots.
  - Endpoints `GET`/`POST /api/v1/analysis-runs/{run_id}/reports`, `GET /reports/{id}`, `GET /reports/{id}/export`, `GET /projects/{id}/history/compare`, `GET /workspaces/{id}/audit-logs` (`ADMIN+`), `DELETE /workspaces/{id}/members/{user_id}` (`ADMIN+`), and `GET /admin/audit-logs` & `GET /admin/jobs` (`SUPER_ADMIN`).
- **Reporting, Comparison & Audit Trail UI (`apps/web`, `packages/shared`):**
  - Added `/reports`, `/analysis/[runId]/reports` (13-section viewer + Markdown/PDF exports), `/projects/[projectId]/compare` (snapshot comparison), and Workspace Audit Trail + member removal controls in `/workspaces/[workspaceId]`.
- **Tests:** Added `tests/unit/test_phase8_reporting.py` (2 unit tests) and `tests/integration/test_phase8_reporting_api.py` (1 end-to-end report/PDF/MD/compare/RBAC/audit integration test).

## [0.8.0-phase7] — 2026-12-03 (Phase 7: Engineering Recommendations & Change-Impact Intelligence)

### Added
- **Recommendation & Impact Core (`packages/analysis-core/src/analysis_core/recommendations`):**
  - `generate_refactoring_recommendations`: Deterministic evidence-backed refactoring suggestions anchored to exact lines for complexity hotspots, import cycles, coupling anomalies, duplicate blocks, and security hardening.
  - `generate_testing_recommendations`: Symbol-aware testing gap detector generating `pytest` (Python) and `vitest` (JS/TS) starter scaffolds for untested high-complexity functions and API handlers.
  - `analyze_change_impact`: NetworkX reverse-dependency blast radius analyzer computing direct dependents, transitive dependents, impacted API endpoints, related security findings, and recommended regression test targets.
  - `build_modernization_roadmap`: 4-wave sequenced modernization plan grouping security stabilization, test harnesses, structural decoupling, and duplication/schema cleanup with explicit `is_estimate = True` effort bounds and Markdown output.
- **Database, Worker & REST API (`apps/api`, `apps/worker`):**
  - Alembic migration `0007_phase7_recommendations.py` creating `refactoring_recommendations` and `test_recommendations`, plus worker persistence of `MODERNIZATION_ROADMAP` documentation records.
  - Endpoints `GET /api/v1/analysis-runs/{run_id}/recommendations/refactoring`, `GET /recommendations/testing`, `POST /change-impact`, and `GET /recommendations/roadmap` with tenant isolation.
- **Modernization Console UI (`apps/web`, `packages/shared`):**
  - Added `/recommendations` directory page and `/analysis/[runId]/recommendations` 4-tab workspace featuring category-filtered refactoring cards, copyable test scaffolds, interactive change-impact simulator, and Markdown-exportable modernization roadmaps.
- **Tests:** Added `tests/unit/test_phase7_recommendations.py` (1 comprehensive unit test) and `tests/integration/test_phase7_recommendations_api.py` (1 end-to-end persistence/API/404/isolation integration test).

## [0.7.0-phase6] — 2026-12-03 (Phase 6: AI Repository Copilot)

### Added
- **AI Intelligence Core (`packages/ai-core/src/ai_core`):**
  - Implemented symbol/line-window repository code chunking with secret redaction, 1536-d deterministic feature-hash embeddings, and hybrid cosine + lexical ranking (`embeddings.py`).
  - Added multi-provider REST adapters (`GeminiProvider`, `ClaudeProvider`, `OpenAIProvider`) decoupled behind `LLMProviderAdapter` (`providers.py`) with `httpx.Client` injection support.
  - Built LangGraph `StateGraph` Copilot workflow (`copilot_agent.py`) enforcing workspace `allow_code_egress` privacy opt-in, prompt-injection data fencing (`<untrusted_repository_context>`), deterministic no-egress fallback (`LOCAL_GROUNDED`), and repository-bounded citation verification.
- **Database, Encryption, Worker & REST API (`apps/api`, `apps/worker`):**
  - Alembic migration `0006_phase6_ai_copilot.py` creating `provider_configurations`, `code_embeddings` (`pgvector` `Vector(1536)` on PostgreSQL / JSON on SQLite), `ai_conversations`, and `ai_messages`.
  - Added Fernet key encryption helpers (`encrypt_secret`, `decrypt_secret`, `mask_secret_hint`) derived from `APP_ENCRYPTION_KEY`, and integrated `AnalysisJobStage.EMBED` into `ingestion_pipeline.py`.
  - Added endpoints `GET`/`PUT /api/v1/workspaces/{workspace_id}/ai-config` (`WORKSPACE_OWNER+` update RBAC), `GET`/`POST /projects/{project_id}/conversations`, `GET /conversations/{conversation_id}`, and `POST /conversations/{conversation_id}/messages`.
- **Frontend Copilot & Privacy UI (`apps/web`, `packages/shared`):**
  - Added Copilot directory (`/copilot`), interactive per-run Copilot chat view (`/analysis/[runId]/copilot`) with verified file/line citation previews and token telemetry, plus Workspace AI privacy & encrypted API key controls (`/workspaces/[workspaceId]`).
- **Tests:** Added `tests/unit/test_phase6_ai_core.py` (3 tests) and `tests/integration/test_phase6_copilot_api.py` (1 end-to-end RBAC, encryption, local/external Copilot, citation sanitization, and isolation test).

## [0.6.0-phase5] — 2026-12-03 (Phase 5: Architecture, API & Database Intelligence)

### Added
- **API & Database Extractors (`packages/analysis-core/src/analysis_core/intelligence`):**
  - Multi-framework `extract_api_endpoints` supporting Python (FastAPI, Flask, Django) and JS/TS (Express, NestJS, Next.js App Router) with confidence scores, handler locations, and auth/request/response schema hints, plus `build_openapi_spec` (OpenAPI 3.1.0 JSON) and `build_markdown_api_docs` exporters.
  - Multi-source `extract_database_schema` supporting SQLAlchemy ORM, Prisma (`schema.prisma`), and SQL DDL (`CREATE TABLE`) with explicit classification between **declared foreign keys** (`is_declared=True`) and **heuristic naming-convention inferences** (`is_declared=False`).
- **Database, Worker & REST API (`apps/api`, `apps/worker`):**
  - Alembic migration `0005_phase5_api_and_db_intelligence.py` adding `api_endpoints`, `database_entities`, `database_relationships`, and `documentation_records`.
  - Worker `API_DB` stage (`AnalysisJobStage.API_DB`) extracting and persisting endpoints, OpenAPI/Markdown docs, and DB schema entities/relationships.
  - Endpoints `/api/v1/analysis-runs/{run_id}/architecture`, `/api-endpoints`, `/api-endpoints/export`, and `/database-schema` with tenant & RBAC isolation.
- **Interactive React Flow UI (`apps/web`, `packages/shared`):**
  - Added `@xyflow/react` interactive Architecture Diagram (`ArchitectureFlowCanvas`) and Database ER Diagram (`ErDiagramCanvas`) with zoom, pan, minimap, layer/edge filters, search, and inspector drawers, plus API Intelligence table & OpenAPI/Markdown download actions.
  - Added directory routes (`/architecture`, `/api-intelligence`, `/database-schema`) and per-run visualization pages (`/analysis/[runId]/architecture`, `/analysis/[runId]/api`, `/analysis/[runId]/database`).
- **Tests:** Added `tests/unit/test_phase5_api_db.py` (2 unit tests) and `tests/integration/test_phase5_intelligence_api.py` (1 end-to-end API/ER/isolation integration test).

## [0.5.0-phase4] — 2026-12-03 (Phase 4: Security & Technical Debt)

### Added
- **Security Scanners & Redaction (`packages/analysis-core/src/analysis_core/security`):**
  - Controlled subprocess adapters `SemgrepScannerAdapter` and `OsvScannerAdapter` (`shell=False`, timeout, normalized JSON parsing, explicit `TOOL_UNAVAILABLE`/`ERROR` coverage tracking without fabricating findings).
  - Secret redaction (`redact_sensitive_snippet`) and deterministic `CUSTOM_RULE` Python AST / JS-TS security pattern scanner.
  - Prioritized Technical Debt register (`build_technical_debt_register`) combining security findings, vulnerable/unused dependencies, circular dependency cycles, complexity hotspots, high coupling, and code duplication with estimated effort ranges (`is_estimate=True`).
- **Database, Worker, API & UI:**
  - Alembic migration `0004_phase4_security_and_debt.py` adding `security_findings` and `technical_debt_items`, wired into the worker `SECURITY` stage.
  - Endpoints `/api/v1/analysis-runs/{run_id}/security`, `/api/v1/security-findings/{finding_id}` (`DEVELOPER+` triage), and `/api/v1/analysis-runs/{run_id}/technical-debt`.
  - Frontend Security Findings (coverage cards, severity filters, triage actions) and Technical Debt Register views.
- **Tests:** Added `tests/unit/test_phase4_security_debt.py` (4 tests) and `tests/integration/test_phase4_security_api.py` (1 end-to-end API/RBAC/redaction test).

## [0.4.0-phase3] — 2026-12-03 (Phase 3: Static Analysis Engine)

### Added
- **Language Adapters (`packages/language-adapters`):**
  - `PythonAdapter` (Python `ast` with `tree-sitter-python` fallback on syntax errors) and `JsTsAdapter` (`tree-sitter-javascript`, `tree-sitter-typescript` TS & TSX).
  - Extracts classes, methods, sync/async functions, decorators, imports/requires, cyclomatic complexity, max nesting depth, and LOC/SLOC.
- **Static Analysis Core (`packages/analysis-core`):**
  - NetworkX internal dependency graph (`analyze_dependencies`) with simple cycle detection, DAG condensation depth, fan-in/fan-out/instability coupling metrics, and heuristic unused direct dependency candidates.
  - Code quality & duplication engine (`analyze_quality_metrics`) distinguishing `MEASURED` AST/file/function metrics from `HEURISTIC` maintainability indicators, plus 6-line normalized duplicate block detection.
  - Evidence-backed architectural role/layer classification (`extract_architecture`).
- **Database, Worker, API & UI:**
  - Alembic migration `0003_phase3_static_analysis.py` (`architecture_nodes`, `architecture_edges`, `dependencies`, `quality_metrics`).
  - Worker `PARSE` stage wired into `execute_ingestion_run`; added `/api/v1/analysis-runs/{run_id}/dependencies` and `/api/v1/analysis-runs/{run_id}/quality`.
  - Added `/dependencies`, `/quality`, `/analysis/[runId]/dependencies`, and `/analysis/[runId]/quality` UI pages.
- **CI & Fixtures:**
  - Fixed `.github/workflows/ci.yml` `pnpm/action-setup@v4` conflict with `packageManager`.
  - Added `tests/fixtures/python_sample` and `tests/fixtures/ts_js_sample` + Phase 3 unit and API integration tests.

## [0.3.0-phase2] — 2026-12-03 (Phase 2: Repository Ingestion)

### Added
- **Ingestion Core (`packages/analysis-core`):**
  - Hardened ZIP extractor (`safe_extract_zip`) rejecting path traversal / Zip Slip, symlinks, oversized archives, and zip bombs, with compact snapshot storage (`get_run_snapshot_dir`).
  - Repository indexer (`index_repository`), language & support-tier detector (`detect_language`), deterministic framework detector (`detect_frameworks` for React, Next.js, Express, NestJS, Vue, Angular, Django, Flask, FastAPI), and GitHub REST connector (`GitHubConnector`).
- **Worker & Database (`apps/worker`, `apps/api`):**
  - Celery app (`codemind_worker.celery_app`), retry-enabled task (`codemind.ingest_repository`), and shared `execute_ingestion_run` pipeline.
  - Alembic migration `0002_phase2_repository_ingestion.py` adding `repositories`, `repository_branches`, `repository_commits`, `analysis_runs`, `analysis_jobs`, `repository_files`, and `detected_languages`.
  - Tenant-isolated REST routes for ZIP upload, GitHub inspect/connect, re-analysis, analysis run tracking, file tree filtering, and safe file preview.
- **Frontend (`apps/web`, `@codemind/shared`):**
  - Updated project detail page with ZIP Upload, GitHub Inspector/Connector, and live run polling; added `/explorer` directory and `/repositories/[repoId]` file explorer + code viewer.
- **Tests:** Added 13 unit/security tests (`tests/unit/test_phase2_ingestion.py`) and 2 integration tests (`tests/integration/test_phase2_ingestion_api.py`).

## [0.2.0-phase1] — 2026-12-03 (Phase 1: Frontend, Authentication & Workspace)

### Added
- **Backend (`apps/api`):**
  - FastAPI application entrypoint (`codemind_api.main`) with `/api/v1` routing, CORS middleware, `X-Request-ID` tracing, and standard success/error JSON envelopes.
  - SQLAlchemy 2.x models (`User`, `UserSession`, `AuthToken`, `Workspace`, `WorkspaceMember`, `Project`, `AuditLog`) and Alembic migration `0001_phase1_identity_workspace_projects.py`.
  - Argon2id password hashing, HS256 JWT access tokens, HttpOnly session refresh rotation, double-submit `X-CSRF-Token` validation, email verification, and password reset flows.
  - Workspace, member RBAC (`WORKSPACE_OWNER`, `ADMIN`, `DEVELOPER`, `VIEWER`), project CRUD/archive/delete, and project audit history endpoints with strict backend tenant isolation.
- **Frontend (`apps/web`, `packages/shared`, `packages/ui`):**
  - Shared Zod contracts and RBAC helpers in `@codemind/shared`; dark-first UI primitives in `@codemind/ui`.
  - Next.js 15 App Router frontend with TanStack Query and Tailwind CSS: public landing page (`/`), `/login`, `/register`, `/verify-email`, `/forgot-password`, `/dashboard`, `/workspaces`, `/workspaces/[workspaceId]`, `/projects`, `/projects/[projectId]`, `/settings`, and honest roadmap placeholders under `/modules/[slug]`.
- **Testing & CI:**
  - Added `tests/unit/test_phase1_security.py` and `tests/integration/test_phase1_api_auth_rbac.py` covering Alembic migration execution, auth lifecycle, CSRF checks, RBAC thresholds, and cross-tenant denial.
  - Updated `.github/workflows/ci.yml`, `scripts/dev-check.ps1`, `scripts/dev-check.sh`, and `infrastructure/docker/` Dockerfiles.

## [0.1.0-phase0] — 2026-12-02 (Phase 0: Project Discovery & Foundation)

### Added
- Initialized Git repository on `main`, monorepo directory layout, living governance docs, `docs/` technical and academic specifications, `.env.example`, `docker-compose.yml`, CI skeleton, and Phase 0 verification tests.
