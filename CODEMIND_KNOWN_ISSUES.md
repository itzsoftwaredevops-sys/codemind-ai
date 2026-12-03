# CODEMIND AI — Known Issues & Limitations

## Active Limitations & Environmental Debt

1. **Docker & PostgreSQL/Redis Not Installed on Local Host (`KI-001`):**
   - `docker`, PostgreSQL, and Redis services are not installed on the local Windows host.
   - **Impact:** `docker-compose.yml` could not be started locally, Phase 1–4 Alembic migrations + integration tests ran against SQLite rather than PostgreSQL 16, and live Celery worker execution against a Redis broker could not be verified locally (`JOB_DISPATCH_MODE=auto` routes to the inline `BackgroundTasks` adapter when Redis is unreachable).
   - **Mitigation:** All Phase 1–4 models and migrations use cross-dialect SQLAlchemy types (`sa.Uuid`, `sa.JSON`, `DateTime(timezone=True)`). Install Docker Desktop or local PostgreSQL 16 + `pgvector` and Redis to exercise live Celery worker processes and PostgreSQL.

2. **Host Python Version 3.14.5 (`KI-002`):**
   - Host `.venv` runs Python `3.14.5`. All Phase 1–3 dependencies (`fastapi`, `sqlalchemy`, `alembic`, `pydantic`, `psycopg[binary]`, `argon2-cffi`, `celery`, `redis`, `tree-sitter`, `networkx`, `ruff`, `mypy`, `pytest`) installed and passed on Python `3.14.5`.
   - **Remaining Risk:** Future AI/ML dependencies (`langgraph`, `pgvector`, `pymupdf`/PDF generators) will require Python 3.14 wheel verification in Phases 6–8; Dockerfiles pin `python:3.12-slim` as baseline.

3. **SMTP Email Delivery Not Configured (`KI-003`):**
   - Outbound SMTP/transactional email delivery is not wired yet.
   - **Mitigation:** Verification and password-reset tokens are hashed with SHA-256 and stored in `auth_tokens`. Only when `APP_ENV` is `development`/`test` AND `DEV_EXPOSE_AUTH_TOKENS=true` does the API return a dev preview token; in `production`, token exposure is strictly disabled.

4. **Browser E2E UI Tests Deferred (`KI-004`):**
   - Frontend TypeScript strict check, ESLint, and Next.js production build (`next build`) ran and passed, and backend API endpoints were tested via FastAPI `TestClient`. Automated Playwright browser E2E tests driving Next.js against a live Uvicorn instance are not yet added.

5. **Semgrep & OSV-Scanner Binaries Unavailable on Native Windows Host (`KI-005`):**
   - Neither `semgrep` nor `osv-scanner` is installed on the Windows host (`Semgrep` CLI requires Linux/macOS/WSL).
   - **Mitigation:** `SemgrepScannerAdapter` and `OsvScannerAdapter` execute in controlled `shell=False` subprocesses when installed (e.g., Linux workers/CI) and transparently report `TOOL_UNAVAILABLE` in `coverage_summary["security_scan"]` without fabricating findings. Both JSON parsers and subprocess constraints are covered by unit tests, and `CUSTOM_RULE` AST & secret-hygiene scanning runs natively on all platforms.
