# Private Beta Security Checklist

Pre-launch security controls required before opening Private Beta invitations on Firebase App Hosting + Google Cloud Run (`europe-west4`).

---

## 1. Access Control & Private Beta Gate

- [x] **Invite-Only Registration:** `INVITE_ONLY_REGISTRATION=true` implemented in [`auth_service.py`](../../apps/api/src/codemind_api/services/auth_service.py), returning HTTP `403 INVITE_REQUIRED` unless email is in `BETA_ALLOWED_EMAILS` or matches `BETA_INVITE_CODES` via constant-time `hmac.compare_digest`.
- [x] **Rate Limiting Active:** Sliding window limits active on `/auth/register`, `/auth/login`, and `/auth/password-reset/request`.
- [x] **Dev Token Exposure Disabled:** `APP_ENV=production` disables `can_expose_dev_tokens` (`DEV_EXPOSE_AUTH_TOKENS` overridden).
- [ ] **Beta Credentials Provisioned:** Generate high-entropy `BETA_INVITE_CODES` in Secret Manager before enabling public beta traffic (Stage 11C).

## 2. Secrets, Cookies & Transport

- [ ] Generate unique production secrets in **Google Secret Manager** (`JWT_SECRET_KEY >= 32 bytes`, `APP_ENCRYPTION_KEY` valid Fernet key, unique Cloud SQL password).
- [x] Same-origin `/api/v1/[...path]` proxy implemented in `@codemind/web` so `HttpOnly` refresh cookies and `X-CSRF-Token` work natively under `COOKIE_SECURE=true` and `COOKIE_SAMESITE=lax`.
- [ ] Restrict `CORS_ORIGINS` strictly to the deployed `https://<backend>.europe-west4.hosted.app` origin (never `*` with credentials).
- [x] Workload Identity Federation (`.github/workflows/deploy-gcp-staging.yml`) configured for keyless OIDC deploys (zero static JSON service-account keys).

## 3. Repository Privacy, Storage & AI Boundaries

- [x] **Tenant Isolation Verified:** All workspace/project/repository/run/report/AI endpoints enforce workspace membership and role guards (verified in unit, integration, and Playwright cross-tenant isolation E2E tests).
- [x] **GCS Path Traversal & Zip Bomb Defenses:** `safe_extract_zip` enforces upload/extracted/file caps, symlink rejection, and Zip Slip checks; [`storage.py`](../../packages/analysis-core/src/analysis_core/ingestion/storage.py) validates every GCS relative key and URI against traversal.
- [x] **Non-Root Containers:** Both [`api.Dockerfile`](../../infrastructure/docker/api.Dockerfile) and [`worker.Dockerfile`](../../infrastructure/docker/worker.Dockerfile) execute under non-root `codemind` user.
- [x] **AI Egress Opt-In Default (`false`):** Workspaces cannot transmit source chunks to external LLMs (`GeminiProvider`/`ClaudeProvider`/`OpenAIProvider`) unless workspace owners explicitly enable `allow_code_egress`.
- [ ] Apply uniform bucket-level access, `--public-access-prevention`, and 30-day `archives/` deletion lifecycle on GCS bucket during Stage 11C provisioning.
