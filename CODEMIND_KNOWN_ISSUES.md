# CODEMIND AI — Known Issues & Limitations

## Active Limitations & Environmental Debt

1. **Docker & PostgreSQL/Redis Not Installed on Local Host (`KI-001`):**
   - `docker`, PostgreSQL, and Redis services are not installed on the local Windows host.
   - **Impact:** `docker-compose.yml` could not be started locally, Phase 1–2 Alembic migrations + integration tests ran against SQLite rather than PostgreSQL 16, and live Celery worker execution against a Redis broker could not be verified locally (`JOB_DISPATCH_MODE=auto` routes to the inline `BackgroundTasks` adapter when Redis is unreachable).
   - **Mitigation:** All Phase 1–2 models and migrations use cross-dialect SQLAlchemy types (`sa.Uuid`, `sa.JSON`, `DateTime(timezone=True)`). Install Docker Desktop or local PostgreSQL 16 + `pgvector` and Redis to exercise live Celery worker processes and PostgreSQL.

2. **Host Python Version 3.14.5 (`KI-002`):**
   - Host `.venv` runs Python `3.14.5`. All Phase 1 packages (`fastapi`, `uvicorn`, `sqlalchemy`, `alembic`, `pydantic`, `psycopg[binary]`, `argon2-cffi`, `pyjwt`, `httpx`, `pytest`, `ruff`, `mypy`) installed cleanly with prebuilt wheels.
   - **Remaining Risk:** Phase 3–4 analysis dependencies (`tree-sitter`, `semgrep`) still need wheel verification when introduced in their respective phases; Dockerfiles pin `python:3.12-slim` as fallback baseline.

3. **SMTP Email Delivery Not Configured in Phase 1 (`KI-003`):**
   - Outbound SMTP/transactional email delivery is not wired yet.
   - **Mitigation:** Verification and password-reset tokens are hashed with SHA-256 and stored in `auth_tokens`. Only when `APP_ENV` is `development`/`test` AND `DEV_EXPOSE_AUTH_TOKENS=true` does the API return a dev preview token; in `production`, token exposure is strictly disabled.

4. **Browser E2E UI Tests Deferred (`KI-004`):**
   - Frontend TypeScript strict check, ESLint, and Next.js production build (`next build`) ran and passed, and backend API endpoints were tested via FastAPI `TestClient`. Automated Playwright browser E2E tests driving Next.js against a live Uvicorn instance are not yet added.
