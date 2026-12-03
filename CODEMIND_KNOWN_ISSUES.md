# CODEMIND AI — Known Issues & Limitations

## Active Limitations & Phase 10 Remediation Register

1. **Docker, PostgreSQL (`pgvector`), and Redis Absent on Local Host (`KI-001`):**
   - `docker` (`Docker Desktop`), WSL Linux distributions, PostgreSQL (`psql`), and Redis (`redis-cli`) are not installed on the local Windows evaluation host.
   - **Impact:** `docker-compose.yml` could not be launched locally; Phases 1–9 Alembic migrations (`0001_phase1` -> `0008_phase8`) and integration tests ran against temporary SQLite databases rather than PostgreSQL 16 + `pgvector`; live Celery broker queueing, worker task retries, and container restart persistence remain unverified (`IMPLEMENTED_NOT_VERIFIED`). Additionally, `ingestion_pipeline.py` retry behavior currently appends rather than resets prior partial attempt rows and misattributes worker failures to `AnalysisJobStage.INGEST` (`P0-3`).
   - **Target Resolution:** Phase 10 Workstream `10.3` (idempotent retry cleanup + live Docker/PostgreSQL/Redis/Celery verification on Linux/CI or Docker-enabled host).

2. **Python 3.14 Host Compatibility Verified; SQL Vector Pushdown Pending (`KI-002`):**
   - Host `.venv` runs Python `3.14.5`, on which all Phase 1–9 dependencies (`fastapi`, `sqlalchemy`, `alembic`, `pydantic`, `psycopg[binary]`, `argon2-cffi`, `celery`, `redis`, `tree-sitter`, `networkx`, `langgraph`, `pgvector`, `fpdf2`, `httpx`, `ruff`, `mypy`, `pytest`) installed and passed (`51 passed`). Containers remain pinned to `python:3.12-slim` (matching GitHub Actions CI).
   - **Remaining Gap:** `ai_service.py` still fetches `CodeEmbedding` rows into Python memory for similarity scoring instead of pushing `pgvector` `<=>` cosine distance queries to PostgreSQL when the PostgreSQL dialect is active (`P2-3`).

3. **SMTP Email Delivery Not Configured (`KI-003`):**
   - Outbound SMTP/transactional email delivery is not wired yet.
   - **Mitigation:** Verification and password-reset tokens are SHA-256 hashed in `auth_tokens`. Token return in API responses is permitted ONLY when `APP_ENV` is `development`/`test` AND `DEV_EXPOSE_AUTH_TOKENS=true`; `production` strictly suppresses token exposure (verified in `test_phase9_security_and_benchmarks.py`).

4. **Automated Playwright Browser E2E Suite Pending (`KI-004`):**
   - Frontend TypeScript strict checking (`tsc --noEmit`), ESLint (`next lint`), and production compilation (`next build` across 36 App Router routes) pass, and backend routes are tested via FastAPI `TestClient`. Real browser workflows (cookie persistence, CSRF enforcement, file uploads, React Flow interactions, Copilot Q&A, PDF/MD downloads, cross-tenant denial) have not yet run under Playwright.
   - **Target Resolution:** Phase 10 Workstream `10.5` (`Step 10D`).

5. **`semgrep` & `osv-scanner` Binaries Absent on Host and in `worker.Dockerfile` (`KI-005`):**
   - Neither `semgrep` nor `osv-scanner` is installed on the Windows host (`Semgrep` CLI targets Linux/macOS/WSL) or yet added to `infrastructure/docker/worker.Dockerfile`.
   - **Mitigation:** `SemgrepScannerAdapter` and `OsvScannerAdapter` execute in `shell=False` subprocesses with explicit timeout caps and report `TOOL_UNAVAILABLE` / `ERROR` in `coverage_summary["security_scan"]` rather than pretending clean scans. Real Linux/Docker scanner verification against positive and negative control repos is scheduled in Phase 10 Workstream `10.4` (`Step 10C`).

6. **Phase 10 Audit Security & Hygiene Findings Open (`KI-006`):**
   - Independent codebase inspection (`docs/audit/PHASE10_CODEBASE_AUDIT.md`) identified items queued for immediate remediation prior to `v1.0.0-rc.1`:
     - **`P0-1`:** `GitHubConnector` (`github_connector.py`) interpolates branch/tag `ref` into `/commits/{ref}` and `/zipball/{ref}` without strict validation/encoding and enables `follow_redirects=True` without target host validation.
     - **`P0-2` / `P1-5`:** `GeminiProvider` (`packages/ai-core/src/ai_core/providers.py`) interpolates workspace `model_name` into API URLs without character allowlisting, and external LLM adapters lack HTTP `429`/`5xx` retry/backoff.
     - **`P1-3`:** Authentication routes (`/login`, `/register`, `/password-reset/request`) lack sliding-window rate limiting / brute-force lockout protection.
     - **`P2-2`:** `pnpm audit --prod` reports `5` transitive vulnerabilities (`2 moderate`, `3 high` in `postcss` via `next` `15.2.4`).
     - **`P2-4` / `P2-5`:** Binary download helpers in `apps/web/src/lib/api.ts` skip `tryRefreshSession()` on `401`, and `apps/api` lacks a catch-all `Exception` JSON error envelope handler.
