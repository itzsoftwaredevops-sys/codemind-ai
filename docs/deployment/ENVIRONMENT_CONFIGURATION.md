# Environment Configuration Matrix

Every environment variable loaded by `apps/api`, `apps/worker`, and `apps/web` is documented here and templated in [`.env.example`](../../.env.example).

> **Rule:** Never commit `.env` files, JSON service-account keys, or real cryptographic secrets to Git. Store production/staging secrets in **Google Secret Manager**.

---

## 1. API & Worker Variables (`apps/api`, `apps/worker`)

| Variable | Local Default | Staging / Private Beta | Storage Location | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `APP_ENV` | `development` | `production` | Env var | Controls prod enforcement & suppresses dev auth token exposure |
| `APP_LOG_FORMAT` | `text` | `json` | Env var | Emits Cloud Logging JSON (`severity`, `logger`, `message`, `timestamp`) |
| `LOG_LEVEL` | `INFO` | `INFO` | Env var | Python root logger level |
| `CORS_ORIGINS` | `http://localhost:3000` | `https://<app>.europe-west4.hosted.app` | Env var | Explicit CORS origin allowlist |
| `JWT_SECRET_KEY` | placeholder | `>=32` random bytes (`openssl rand -hex 32`) | **Secret Manager** | HS256 JWT signing key |
| `APP_ENCRYPTION_KEY` | placeholder | Fernet key (`Fernet.generate_key()`) | **Secret Manager** | Symmetric encryption of stored workspace LLM keys |
| `COOKIE_SECURE` | `false` | `true` | Env var | Requires HTTPS transport for auth/CSRF cookies |
| `COOKIE_DOMAIN` | `""` (host-only) | `""` (with Next.js proxy) or custom root domain | Env var | Cookie `Domain` attribute (`None` when blank) |
| `COOKIE_SAMESITE` | `lax` | `lax` (proxied) | Env var | `lax`, `strict`, or `none` |
| `DEV_EXPOSE_AUTH_TOKENS` | `false` | `false` | Env var | Always blocked when `APP_ENV=production` |
| `INVITE_ONLY_REGISTRATION` | `false` | `true` | Env var | Enables Private Beta gate returning `403 INVITE_REQUIRED` |
| `BETA_INVITE_CODES` | `""` | Comma-separated codes | **Secret Manager** | Constant-time (`hmac.compare_digest`) beta invite codes |
| `BETA_ALLOWED_EMAILS` | `""` | Comma-separated lowercase emails | Env / Secret | Pre-approved beta emails bypassing invite code |
| `SKIP_MIGRATIONS_ON_BOOT` | `false` | `true` | Env var | Skips container boot `alembic upgrade head` when Cloud Run Job runs migrations |
| `DATABASE_URL` | `sqlite:///./storage/codemind_dev.db` | `postgresql+psycopg://codemind:<PASS>@<PRIVATE_IP>:5432/codemind` | **Secret Manager** | Cloud SQL PG16 + `pgvector` DSN |
| `REDIS_URL` | `redis://localhost:6379/0` | `redis://<MEMSTORE_IP>:6379/0` | **Secret Manager** | Readiness check & Redis connection |
| `CELERY_BROKER_URL` | `redis://localhost:6379/1` | `redis://<MEMSTORE_IP>:6379/1` | **Secret Manager** | Celery task queue broker |
| `CELERY_RESULT_BACKEND` | `redis://localhost:6379/2` | `redis://<MEMSTORE_IP>:6379/2` | **Secret Manager** | Celery result store |
| `JOB_DISPATCH_MODE` | `auto` | `celery` | Env var | Forces async Celery dispatch; `/api/v1/ready` requires Redis `ok` |
| `STORAGE_BACKEND` | `local` | `gcs` | Env var | Selects `LocalStorageBackend` vs `GCSStorageBackend` |
| `STORAGE_ROOT` | `./storage` | `/tmp/codemind-storage` (or `/app/storage`) | Env var | Scratch local extraction dir for scanning |
| `GCS_BUCKET_NAME` | `""` | `<project>-codemind-staging` | **Secret / Env** | GCS bucket for archive handoff (`archives/`) and snapshots (`repos/`) |
| `MAX_UPLOAD_SIZE_MB` | `100` | `50` (Private Beta cap recommended) | Env var | Maximum uploaded ZIP size |
| `MAX_EXTRACTED_SIZE_MB` | `500` | `250` | Env var | Maximum extracted archive size |
| `MAX_ARCHIVE_FILES` | `25000` | `15000` | Env var | Maximum extracted files per run |
| `AI_ALLOW_EXTERNAL_EGRESS_DEFAULT` | `false` | `false` | Env var | Default workspace egress policy for LLM calls |

---

## 2. Frontend Variables (`apps/web` / Firebase App Hosting)

| Variable | Local Default | Staging (`apphosting.yaml`) | Availability | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `NEXT_PUBLIC_API_BASE_URL` | `http://localhost:8000/api/v1` | `/api/v1` | `BUILD`, `RUNTIME` | Routes browser requests through same-origin proxy |
| `API_UPSTREAM_URL` | `http://127.0.0.1:8000` | `https://codemind-api-staging-...run.app` | `RUNTIME` (**Secret**) | Server-side target for [`/api/v1/[...path]`](../../apps/web/src/app/api/v1/%5B...path%5D/route.ts) |
| `NODE_ENV` | `development` | `production` | `RUNTIME` | Next.js standalone production runtime |
