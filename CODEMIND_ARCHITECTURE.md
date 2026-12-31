# CODEMIND AI — Living Architecture Summary

> Authoritative detailed specifications live in [`docs/architecture/SYSTEM_ARCHITECTURE.md`](./docs/architecture/SYSTEM_ARCHITECTURE.md), [`docs/architecture/DATABASE_DESIGN.md`](./docs/architecture/DATABASE_DESIGN.md), and [`docs/architecture/ADR.md`](./docs/architecture/ADR.md).

## Architectural Style

**Modular Monolith (`apps/api`) + Independent Background Workers (`apps/worker`) + Dedicated Frontend (`apps/web`)**, backed by **PostgreSQL (with `pgvector`)** and **Redis**.

## Implemented State (Through Phase 9 — Platform Complete)

- **Language Adapters (`packages/language-adapters`):** `PythonAdapter` (Python `ast` + Tree-sitter fallback) and `JsTsAdapter` (Tree-sitter JS/TS/TSX).
- **Analysis Core (`packages/analysis-core`):**
  - `ingestion.*`: Hardened ZIP extraction, file indexing, language/framework detection, GitHub REST connector.
  - `static_analysis.*`: Manifest dependency parsing, NetworkX internal import graph, measured complexity/LOC/duplication + heuristic maintainability, AST-backed architecture nodes/edges.
  - `security.*`: Controlled `SemgrepScannerAdapter` & `OsvScannerAdapter` subprocess wrappers, secret redaction, `CUSTOM_RULE` static checks, and `build_technical_debt_register`.
  - `intelligence.*`: Multi-framework API endpoint extraction (`extract_api_endpoints`, OpenAPI 3.1 & Markdown generators) and DB schema extraction (`extract_database_schema`, declared vs heuristic FK classification).
  - `recommendations.*`: Evidence-backed refactoring suggestions, symbol-accurate testing gap scaffolds, NetworkX reverse-dependency change-impact analysis, and 4-wave modernization roadmap builder.
  - `reporting.*`: 13-section engineering assessment report engine (Web JSON, Markdown, and binary PDF via `fpdf2`) and cross-commit snapshot diffing (`compare_analysis_snapshots`).
- **AI Core (`packages/ai-core`):**
  - `embeddings`: AST/symbol-aligned source chunker with secret redaction, 1536-d normalized feature-hash embeddings, and hybrid cosine + lexical retrieval.
  - `providers`: Provider-independent `GeminiProvider`, `ClaudeProvider`, and `OpenAIProvider` REST adapters.
  - `copilot_agent`: LangGraph `StateGraph` orchestrating retrieval, workspace egress opt-in checks, prompt-injection fencing, `LOCAL_GROUNDED` vs `EXTERNAL_LLM` execution, and citation verification.
- **Backend & Worker (`apps/api`, `apps/worker`):**
  - Migrations `0001_phase1` through `0008_phase8` implementing all 30 planned database entities.
  - Worker pipeline executes all 6 stages sequentially: `INGEST` -> `PARSE` -> `SECURITY` -> `API_DB` -> `EMBED` + recommendations -> `REPORT`.
- **Frontend (`apps/web`, `packages/shared`, `packages/ui`):** Next.js 15 App Router console covering landing, auth, workspaces (AI privacy, member removal, audit trail), projects (snapshot comparison), explorer, dependencies, code quality, security findings triage, technical debt register, React Flow architecture & ER diagrams, API docs/exports, interactive Repository Copilot Q&A, 4-tab Modernization Console, and 13-section Reports/Exports.
- **Evaluation & Production Readiness (Phase 9):** Empirical ground-truth benchmark corpus (`tests/benchmarks/`), `scripts/run_benchmarks.py`, recorded thesis evidence (`docs/research/PHASE9_EVALUATION_REPORT.md`), production deployment checklist (`docs/development/PRODUCTION_DEPLOYMENT.md`), and container build definitions (`infrastructure/docker/*`).

## Phase 10 Hardened Architecture & Verified Runtime State (`v1.0.0-rc.1`)

- **Vector Retrieval Execution Path:** `code_embeddings` uses `EmbeddingVector` (`pgvector` `Vector(1536)` on PostgreSQL, `JSON` on SQLite). `apps/api/src/codemind_api/services/ai_service.py` (`_load_candidate_embeddings`) pushes top-K cosine similarity (`<=>`) directly to PostgreSQL when connected to PostgreSQL and falls back transparently on SQLite (verified live in CI Run `47128551348`).
- **Worker Retry Idempotency & Scanners:** `execute_ingestion_run` (`apps/worker/src/codemind_worker/ingestion_pipeline.py`) resets prior partial stage rows cleanly on retry (`_reset_run_artifacts`), attributes failures accurately per stage (`_mark_stage_failed`), and `infrastructure/docker/worker.Dockerfile` bundles `Semgrep` (`1.188.0`) + `OSV-Scanner` (`2.7.1`) under non-root user `codemind`.
- **External Network & Auth Hardening:** `GitHubConnector` ref/redirect allowlisting, `GeminiProvider`/`ClaudeProvider`/`OpenAIProvider` model allowlists + HTTP `429`/`5xx` retries, and `SlidingWindowRateLimiter` on authentication endpoints are active and tested.

## Phase 11 Cloud Deployment Readiness Architecture (Stage 11B)

- **Shared Object Storage Boundary (`STORAGE_BACKEND=local|gcs`):** `packages/analysis-core/src/analysis_core/ingestion/storage.py` abstracts uploaded ZIP handoff (`archives/`) and extracted snapshot persistence/previews (`repos/<run_hex>/`) across stateless `api` and `worker` Cloud Run containers via `GCSStorageBackend`, while keeping `LocalStorageBackend` unchanged for local dev/Docker Compose.
- **Same-Origin Cookie Proxy & App Hosting:** `apps/web/src/app/api/v1/[...path]/route.ts` forwards browser `/api/v1/*` calls server-side to `API_UPSTREAM_URL` (Cloud Run API) when hosted on Firebase App Hosting (`firebase.json` + `apphosting.yaml`, `output: "standalone"`), keeping `HttpOnly` refresh and `X-CSRF-Token` cookies strictly first-party (`SameSite=Lax`, `COOKIE_SECURE=true`).
- **Cloud Run Operational Controls:** `GET /api/v1/ready` validates PostgreSQL + conditional Redis + GCS configuration; `APP_LOG_FORMAT=json` emits structured Cloud Logging records; `SKIP_MIGRATIONS_ON_BOOT=true` isolates `alembic upgrade head` into an atomic pre-rollout Cloud Run Job; `INVITE_ONLY_REGISTRATION` gates Private Beta signups via constant-time invite/allowlist verification.
- **UI & Functional Parity Architecture (`feat/codemind-ui-functional-parity`):** Champagne-gold dark editorial design system (`packages/ui/src/index.tsx`, `apps/web/src/app/globals.css`, `@fontsource/inter`, `@fontsource/jetbrains-mono`), byte-exact brand assets rendered via `<BrandImage />` (`next/image` `unoptimized`) under `apps/web/public/brand/`, isolated redistributable landing sample (`apps/web/src/data/public-sample.json` generated deterministically by `scripts/generate_public_sample.py`), bounded `GET /api/v1/workspaces/navigation-summary` feeding `<AppShell>`, `<CommandPalette>`, and `<ModuleRunPicker>`, scanner-aware `unassessed_findings` diff classification (`commit_diff.py`), white-page editorial PDF export with scope/limitation banner (`assessment_report.py`), custom `ErSkipArcEdge` non-overlapping ER routing (`er-diagram-flow.tsx`), and full TanStack Query cache clearing on logout or account switch (`providers.tsx`).
- **Stage 11B.2 Hardening Additions:** Zod `4.6.7` schema contract across `@codemind/shared` and `@codemind/web`; provider-independent transactional email subsystem (`email_service.py` + `email_templates.py`, defaulting to `EMAIL_TRANSPORT=disabled` with `memory`, `file`, and TLS/SSL `smtp` transports); and zero-symlink Windows portable production packager (`scripts/package_web_portable.mjs` / `scripts/verify_portable_web.mjs`) complementing Linux `output: "standalone"` builds (`outputFileTracingRoot` configured in `apps/web/next.config.ts`).
- **Stage 11B.3 / 11B.3.1 CI & Security Governance:** Fresh PR #1 Linux CI (`52916232372` / `52916232371` on `0580b2d`/`8e1595f`) verified `PostgreSQL 16 + pgvector`, `Redis 7`, Celery, `Semgrep 1.190.0`, `OSV-Scanner 2.7.1`, and `pnpm 12.31.0`. Locally prepared Stage 11B.3.1 updates pin all GitHub Actions in `ci.yml` and `ci-infra-and-scanners.yml` to immutable `node24` commit SHAs (`contents: read`, bounded timeouts, deterministic Celery ping loop, production Playwright + smoke job), apply version-scoped JS dev overrides (`0/0/0/0/0` full & prod audits), and add defensive AST/PDF controls (`test_dependency_safety_controls.py`).
