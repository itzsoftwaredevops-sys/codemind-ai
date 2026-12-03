# Production Deployment & Operations Guide — CODEMIND AI

## 1. Pre-Deployment Security Checklist

Before exposing CODEMIND AI outside trusted local development:

1. **Secrets & Cryptography:**
   - Generate a cryptographically random `JWT_SECRET_KEY` (>= 32 bytes).
   - Generate a dedicated `APP_ENCRYPTION_KEY` (>= 32 bytes) used by Fernet encryption for `provider_configurations.encrypted_api_key`.
   - Set strong database credentials (`POSTGRES_PASSWORD`) and never reuse development defaults.
   - Verify `.env` is excluded by `.gitignore` and never committed to Git.

2. **Authentication & Cookie Hardening:**
   - Set `APP_ENV=production`.
   - Set `COOKIE_SECURE=true` behind HTTPS termination.
   - Set `DEV_EXPOSE_AUTH_TOKENS=false` (enforced by `PlatformSettings.can_expose_dev_tokens`).
   - Restrict `CORS_ORIGINS` strictly to your deployed frontend domain(s).

3. **AI Data Privacy Default:**
   - Keep `AI_ALLOW_EXTERNAL_EGRESS_DEFAULT=false`. External LLM transmission remains strictly opt-in per workspace (`WORKSPACE_OWNER` role required).

4. **Database & Worker Pipeline:**
   - Use PostgreSQL 16+ with the `pgvector` extension enabled (`infrastructure/docker/postgres/init.sql`).
   - Run `alembic upgrade head` (`0001_phase1` through `0008_phase8`) prior to serving traffic.
   - Run Celery workers on Linux containers (`infrastructure/docker/worker.Dockerfile`) with Redis broker/result backend (`JOB_DISPATCH_MODE=celery` or `auto`) and install `semgrep` + `osv-scanner` inside the worker runtime for external CLI SAST/SCA coverage.

---

## 2. Containerized Stack Deployment

1. Prepare `.env` from `.env.example` with production secrets.
2. Validate Compose configuration:
   ```bash
   docker compose -f docker-compose.yml config --quiet
   ```
3. Build and start services:
   ```bash
   docker compose up -d --build
   ```
4. Verify API health endpoint:
   ```bash
   curl -fsS http://localhost:8000/api/v1/health
   ```
   Expected JSON contains `"status": "healthy"`, `"database": "ok"`, and `"phase": "phase9"`.

---

## 3. Repository Storage & Retention

- Extracted repository snapshots and generated PDF/Markdown report exports reside under `STORAGE_ROOT`.
- Enforce strict upload caps (`MAX_UPLOAD_SIZE_MB`, `MAX_EXTRACTED_SIZE_MB`, `MAX_ARCHIVE_FILES`) at ingress to prevent disk exhaustion and archive-bomb denial of service.
- Do not mount application credentials or host sockets inside repository extraction temporary directories.

---

## 4. TLS Reverse Proxy & Database Backup / Restore (Phase 10 Operations)

- **Nginx TLS Reverse Proxy Template:** See [`infrastructure/nginx/codemind.conf`](../../infrastructure/nginx/codemind.conf) for TLS 1.2/1.3 termination, `client_max_body_size 110m`, security headers (`HSTS`, `X-Frame-Options`, `X-Content-Type-Options`), and `/api/v1/` + `/` upstream routing.
- **PostgreSQL Backup & Restore Scripts:**
  - Create custom-format database dumps with `./scripts/backup_postgres.sh ./backups` (`pg_dump -Fc --no-owner`).
  - Restore dumps cleanly with `./scripts/restore_postgres.sh ./backups/<dump_file>`.
- **Automated Infrastructure & Container Scanner CI:** `.github/workflows/ci-infra-and-scanners.yml` verifies live `pgvector/pgvector:pg16`, `redis:7-alpine`, Celery workers, and real `semgrep` + `osv-scanner` executions on Linux containers.
