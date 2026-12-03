# CODEMIND AI — Phase 11 Deployment Discovery & Cost Assessment (Stage 11A)

**Assessment Date:** 2026-12-03  
**Verified Code Baseline:** `ffefd25` (`main`, Release Candidate `v1.0.0-rc.1`, clean working tree)  
**Target Deployment Topology:** Firebase App Hosting (Frontend) + Google Cloud (`europe-west4`, Netherlands — Tier 1 Region)  
**Operational Rule:** Zero cloud resources provisioned or modified in Stage 11A; awaits explicit owner approval for Stage 11B/11C.

---

## 1. Local Deployment Tooling Snapshot

| Tool | Local Host Status | Notes |
| :--- | :--- | :--- |
| `git` | Available (`2.55.0`) | `HEAD` verified at `ffefd25`, working tree clean |
| `firebase` (`firebase-tools`) | Available (`15.34.0`) | Installed at user npm prefix; not invoked against any live Firebase project |
| `node` / `pnpm` | Available (`v24.19.0` / `pnpm 12.8.1`) | Monorepo workspaces `@codemind/web`, `@codemind/shared`, `@codemind/ui` |
| `python` | Available (`3.14.5`) | Production Dockerfiles use `python:3.12-slim` |
| `gcloud` CLI / `docker` | Not Installed Locally | Will require `gcloud` installation OR Cloud Build / GitHub Actions Workload Identity Federation (WIF) for container image pushes and Cloud Run deploys |

---

## 2. Codebase & Architecture Compatibility Discovery (18 Checkpoints)

| # | Area Inspected | Observed Repository Reality | Compatibility & Required Stage 11B Adaptations |
| :-: | :--- | :--- | :--- |
| 1 | **Frontend Build Command** | Root `package.json`: `pnpm --filter @codemind/web build` (`next build`). Compiled `36` routes cleanly (`Next.js 15.5.29`, React `19.0.0`). | Requires `output: "standalone"` in `apps/web/next.config.ts` for Firebase App Hosting / Cloud Run packaging. |
| 2 | **Frontend Runtime & Package Manager** | `package.json` specifies `packageManager: "pnpm@12.8.1"`, `engines.node >= 20`. `web.Dockerfile` uses `node:22-alpine`. | Supported by Firebase App Hosting (`pnpm` auto-detected via root `pnpm-lock.yaml`). |
| 3 | **Next.js App Hosting Support** | Uses App Router (`apps/web/src/app`), React Flow, TanStack Query; zero `next/image` optimization or edge-only APIs used. | Compatible with Firebase App Hosting in **`europe-west4`** (requires **Firebase Blaze** plan). |
| 4 | **pnpm Monorepo Root Directory** | `pnpm-lock.yaml` & `pnpm-workspace.yaml` live at repo root `.`, while frontend sits in `apps/web`. | **Critical:** Setting App Hosting `rootDir` to `apps/web` fails missing-lockfile check. Configure `rootDir: "."` with `apphosting.yaml` `scripts.buildCommand`. *(Fallback: standalone Cloud Run `web` service if App Hosting workspace trace hits an edge case.)* |
| 5 | **Workspace Sibling Packages** | `apps/web` depends on `@codemind/shared` (`./src/index.ts`) and `@codemind/ui` (`./src/index.tsx`) via `transpilePackages`. | Resolved automatically when installing/building from repo root `.` via `pnpm --filter @codemind/web build`. |
| 6 | **Custom `apphosting.yaml`** | None present yet. | Required at repo root for `buildCommand`, Cloud Run concurrency/memory/CPU tuning, and `NEXT_PUBLIC_API_BASE_URL`. |
| 7 | **FastAPI Start Command** | `api.Dockerfile` currently runs `alembic upgrade head && uvicorn codemind_api.main:app --host 0.0.0.0 --port 8000`. | **Required Fix:** Bind `${PORT:-8000}` for Cloud Run (`8080` default) and separate DB migrations (`Cloud Run Job`) from multi-replica API container startup. |
| 8 | **Worker Startup Command** | `worker.Dockerfile` runs `celery -A codemind_worker.celery_app:celery_app worker --loglevel=info` (`max_retries=3`), bundling `semgrep 1.188.0` and `osv-scanner 2.7.1` as non-root `codemind`. | Preserves full SAST/SCA + static/embedding execution natively inside Google Cloud containers. |
| 9 | **Worker Execution Lifecycle** | Continuous pull worker (`task_acks_late=True`, `worker_prefetch_multiplier=1`) over Redis broker. | **Cloud Run Worker Pools** support continuous background execution + Direct VPC Egress, but do **not** scale cleanly from zero on arbitrary Redis queues without dedicated queue-metric scaling. Beta requires **`1` active instance** (or optional conversion to finite `Cloud Run Jobs` to scale to zero when idle). |
| 10 | **Database Migration Procedure** | 8 sequential Alembic migrations (`0001_phase1` .. `0008_phase8`); `0006_phase6` executes `CREATE EXTENSION IF NOT EXISTS vector`. Tested on PostgreSQL `16` (`Run 47128551348`). | Cloud SQL PostgreSQL **16** natively supports `pgvector`. Execute extension enablement once via privileged user, then run migrations via Cloud Run Job under least-privilege schema role. |
| 11 | **Object Storage & Local FS Coupling** | `repository_service.py` saves ZIPs to local `STORAGE_ROOT/tmp` and passes disk path to Celery; `ingestion_pipeline.py` extracts to `STORAGE_ROOT/snapshots/<run_id>` and stores local path in `repo.storage_ref`; `get_repository_file_content` reads local disk. | **Critical Gap for Multi-Container Cloud Run:** Ephemeral container disks are not shared across `api` and `worker` and reset on scale/restart. Implement `StorageBackend` (`LocalStorageBackend` default for dev/CI + `GCSStorageBackend` using private Cloud Storage bucket for cloud). (`reporting_service.py` reads DB rows in memory and already works statelessly.) |
| 12 | **Auth, Sessions & Cross-Origin Cookies** | `auth_service.py` sets `HttpOnly`, `samesite="lax"` cookies (`codemind_access_token`, `codemind_refresh_token`, `codemind_csrf_token`); `api.ts` also sends `Bearer` in memory + reads `document.cookie` CSRF. | **Critical Cross-Site Issue:** On `.hosted.app` + `.run.app` (different public suffixes), `samesite="lax"` cookies and cross-site `document.cookie` are blocked. Fix in Stage 11B via Next.js same-origin BFF rewrite/proxy route (`/api/proxy/*` or `/api/v1/*`) OR `app.codemindai.dev` + `api.codemindai.dev` with `COOKIE_DOMAIN=.codemindai.dev`. Also add invite-only Private Beta guard on `/auth/register`. |
| 13 | **Environment Variables & Secrets** | `.env.example` defines all config keys; secrets (`JWT_SECRET_KEY`, `APP_ENCRYPTION_KEY`, `DATABASE_URL`, LLM keys). | All secrets stored in **Google Secret Manager**; only non-sensitive runtime values & `NEXT_PUBLIC_API_BASE_URL` exposed publicly. |
| 14 | **Health & Readiness Endpoints** | `GET /api/v1/health` checks SQL `SELECT 1`. | Keep `/api/v1/health` (backward compatible with Phase 9 tests); add `/api/v1/ready` verifying DB + Redis + GCS readiness cleanly for Cloud Run startup/liveness probes. |
| 15 | **Upload & Timeout Restrictions** | `MAX_UPLOAD_SIZE_MB=100` (`500` MB extracted, `25,000` files, `SCAN_TIMEOUT_SECONDS=300`). | **Cloud Run HTTP/1.1 Limit:** Hard **32 MiB** request body cap unless HTTP/2 (`h2c` streaming) or Direct-to-GCS Signed URL upload is used. Recommend `25 MB` sync beta cap OR Signed GCS Upload URL in Stage 11B. |
| 16 | **External Network Connectivity** | GitHub REST (`api.github.com`, `codeload.github.com`), `api.osv.dev` (`OSV-Scanner`), optional `semgrep.dev`, optional LLM APIs (only when `allow_code_egress=true`). | Configure **Direct VPC Egress (`--vpc-egress=private-ranges-only`)** on Cloud Run API + Worker so Cloud SQL/Memorystore traffic uses private VPC while outbound HTTPS goes direct without requiring Cloud NAT (~$35/mo saved). |
| 17 | **LLM Provider Credentials** | `LOCAL_EXTRACTIVE` runs with zero external API keys. Workspace BYOK encrypted via Fernet (`APP_ENCRYPTION_KEY`); optional env fallbacks in Secret Manager. | Safe default (`AI_ALLOW_EXTERNAL_EGRESS_DEFAULT=false`); zero LLM spend unless workspace owners opt in or configure platform beta key. |
| 18 | **Observability & Logging** | Stdout text formatter (`core/logging.py`), `X-Request-ID` header (`main.py`), DB `AuditLog`. Secret snippets redacted before DB persistence. | Cloud Run ingests stdout to Cloud Logging; add structured JSON logging formatter (`APP_LOG_FORMAT=json`) in Stage 11B for Cloud Logging severity/trace indexing. |

---

## 3. Existing vs. Proposed Target Cloud Architecture

### Existing Local / Docker Compose Architecture (`ffefd25`)
`Browser` -> `Next.js web (:3000)` -> `FastAPI api (:8000)` -> `Local STORAGE_ROOT + PostgreSQL 16 (pgvector) + Redis 7` <-> `Celery worker (Semgrep + OSV-Scanner)`

### Proposed Target Google Cloud + Firebase Architecture (`europe-west4`)

```text
User Browser (HTTPS)
   │
   ▼
Firebase App Hosting (europe-west4 · Next.js 15 + CDN)
   │  (Same-origin API proxy OR custom domain api.codemindai.dev + CORS allowlist)
   ▼
Cloud Run Service: codemind-api (europe-west4 · FastAPI + Uvicorn · Direct VPC Egress)
   ├──► Cloud SQL PostgreSQL 16 + pgvector (Private IP · Automated backups)
   ├──► Cloud Storage Private Bucket: codemind-storage (europe-west4 · Signed URLs + 30d tmp lifecycle)
   ├──► Google Secret Manager (DB creds, Redis auth, JWT/Fernet keys, optional LLM keys)
   └──► Memorystore for Redis (europe-west4 · Private IP · Broker)
          ▲
          │
Cloud Run Worker Pool: codemind-worker (europe-west4 · Celery + Semgrep + OSV-Scanner · Direct VPC Egress)
   └──► Reads ZIP / writes snapshots to Private Cloud Storage + writes results to Cloud SQL PostgreSQL
```

---

## 4. Required Google Cloud Services, Region, Plans & Permissions

* **Selected Single Primary Region:** **`europe-west4` (Netherlands — GCP Tier 1 Region)**. Supported natively by Firebase App Hosting, Cloud Run Services, Cloud Run Worker Pools, Cloud SQL PostgreSQL, Memorystore for Redis, Cloud Storage, Artifact Registry, and Secret Manager — keeping all intra-region data transfer **free** and latency minimal.
* **Required Firebase Plan:** **Blaze Plan (Pay-as-you-go)** — mandatory for Firebase App Hosting and Cloud Run linkage (cannot run App Hosting on Spark free tier).
* **Required GCP APIs (Not Yet Enabled):** `run.googleapis.com`, `sqladmin.googleapis.com`, `redis.googleapis.com`, `storage.googleapis.com`, `secretmanager.googleapis.com`, `artifactregistry.googleapis.com`, `cloudbuild.googleapis.com`, `firebaseapphosting.googleapis.com`, `compute.googleapis.com` (Direct VPC Egress), `servicenetworking.googleapis.com` (Private Services Access for Cloud SQL / Memorystore).
* **Least-Privilege Service Accounts (Separate Roles):**
  * `codemind-api-sa`: `roles/cloudsql.client`, `roles/secretmanager.secretAccessor` (API secrets only), `roles/storage.objectAdmin` (bucket-scoped), `roles/iam.serviceAccountTokenCreator` (only if signing GCS URLs).
  * `codemind-worker-sa`: `roles/cloudsql.client`, `roles/secretmanager.secretAccessor` (DB/Redis/encryption keys only), `roles/storage.objectAdmin` (bucket-scoped).
  * `codemind-deploy-sa` (GitHub Actions via **Workload Identity Federation — zero JSON keys**): `roles/artifactregistry.writer`, `roles/run.admin`, `roles/iam.serviceAccountUser`.
* **Expected Public URLs (Prior to Optional Custom Domain):**
  * Frontend (Staging / Beta): `BACKEND_ID--PROJECT_ID.europe-west4.hosted.app` *(exact domain generated only upon backend creation)*
  * API (Cloud Run, locked by CORS / proxy): `https://codemind-api-<hash>-ez.a.run.app`
  * Optional Custom Domain Candidate (needs domain purchase approval): `app.codemindai.dev` / `api.codemindai.dev`

---

## 5. Estimated Monthly Cost Scenarios (`europe-west4`, USD Estimates)

> **Assumptions & Estimation Notice:** Figures below are **planning estimates** derived from official Google Cloud / Firebase Tier 1 (`europe-west4`) on-demand rate tables (assuming a `730`-hour month, single-zone non-HA for beta/dev unless noted). Actual bills depend on active CPU seconds, database runtime hours, Memorystore uptime, external LLM usage (BYOK incurs \$0 on owner's bill), and outbound egress beyond free tiers.

| Component | Tier 1: Minimal Private Beta (`10–25` invite users) | Tier 2: Moderate Dev / Staging / Eval (`active dev + CI runs`) | Tier 3: Growing Commercial SaaS (`100+` active orgs, HA) |
| :--- | :--- | :--- | :--- |
| **Firebase App Hosting** (`europe-west4`) | ~\$0 – \$5 *(within 10 GiB egress & 180k vCPU-s free tier, `minInstances=0`)* | ~\$5 – \$15 *(light Cloud Build & SSR bursts)* | ~\$25 – \$60 *(`minInstances=1` SSR warm + CDN egress)* |
| **Cloud Run API** (`codemind-api`, HTTP) | ~\$0 – \$5 *(`minInstances=0`, 1 vCPU/512 MiB, covered largely by free tier)* | ~\$5 – \$15 *(frequent E2E/eval requests)* | ~\$35 – \$80 *(`minInstances=1` + concurrency auto-scale)* |
| **Cloud Run Worker** (`codemind-worker`, Celery+Semgrep) | **Option A (Worker Pool, `1` inst always-on 1 vCPU/1 GiB):** ~\$32 – \$38<br>**Option B (On-demand Cloud Run Jobs):** ~\$1 – \$5 | **Worker Pool (`1` inst 1 vCPU/2 GiB):** ~\$35 – \$45 *(or ~\$5–\$10 paused overnight)* | **Worker Pool (`2` inst 2 vCPU/4 GiB):** ~\$135 – \$170 |
| **Cloud SQL PostgreSQL 16 + `pgvector`** | `db-f1-micro` (shared 0.6 GB RAM, 10 GB SSD): **~\$10 – \$12** *(or `db-g1-small` 1.7 GB RAM recommended for embeddings: **~\$27 – \$30**)* | `db-g1-small` / `db-custom-1-3840` (20 GB SSD + backups): **~\$30 – \$55** | `db-custom-2-8192` + **Regional HA (2x)** + 100 GB SSD/PITR: **~\$215 – \$260** |
| **Memorystore for Redis** (Basic / Standard) | **Option A (Basic 1 GiB standalone):** ~\$35 – \$36<br>**Option B (Omitted with Cloud Run Jobs/inline):** \$0 | Basic 1 GiB (`running during sprint`): **~\$35 – \$36** | Standard HA 2–5 GiB (multi-zone failover): **~\$120 – \$220** |
| **Cloud Storage + Artifact Registry + Secret Mgr + Direct VPC** | < \$1 – \$3 *(5–20 GB bucket, <0.5 GB free AR, <6 secrets free, Direct VPC free)* | ~\$3 – \$8 *(container image layers + test repos)* | ~\$15 – \$40 *(lifecycle-managed snapshots/PDFs + images)* |
| **Total Monthly Cloud Est.** | **With always-on Celery+Redis: ~\$78 – \$113 / mo**<br>**Lean academic budget (Cloud Run Job + `db-f1-micro`): ~\$12 – \$25 / mo** | **~\$113 – \$174 / mo** *(or ~\$50 – \$75 if scaled down idle)* | **~\$545 – \$830 / mo** *(full HA multi-zone)* |

---

## 6. Billing Risks, Technical Risks & Mitigations

1. **Always-On Compute Surprise (Worker Pool + Memorystore Redis = ~\$70/mo floor even at 0 traffic):**
   - **Risk:** Keeping a continuous `Celery` worker + `Memorystore 1 GiB` running 24/7 incurs fixed ~\$70/mo even during quiet academic weeks.
   - **Mitigation:** Configure Google Cloud **Budget Alerts (`50%`, `80%`, `100%`)** immediately upon Blaze activation; optionally support `Cloud Run Jobs` (`JOB_DISPATCH_MODE=cloud_run_job`) in Stage 11B so Minimal Beta can run at ~\$12–\$30/mo total if preferred over 24/7 Redis!
2. **External LLM Cost Spike Risk:** Workspace BYOK keeps API keys user-supplied; keep `AI_ALLOW_EXTERNAL_EGRESS_DEFAULT=false` and ensure any owner-supplied platform key in Secret Manager has provider-side hard spend caps.
3. **Ephemeral Container Disk Loss:** Resolved by adding `GCSStorageBackend` in Stage 11B before Cloud Run deploy.
4. **Cross-Site Cookie Rejection (`.hosted.app` vs `.run.app`):** Resolved by adding Next.js same-origin proxy forwarding OR custom subdomain alignment in Stage 11B.
5. **Cloud Run 32 MiB Sync Upload Limit:** Enforce `25 MB` ZIP upload bound on HTTP/1.1 sync uploads OR wire GCS Signed Upload URLs cleanly.
6. **Public Registration Abuse / Arbitrary Repo Flooding:** Add `INVITE_ONLY_REGISTRATION=true` + invite code / allowlist control in Stage 11B/11C before staging/beta URLs go live.

---

## 7. Recommended Stage 11B -> 11D Sequence & Rollback Strategy

### Sequence (Gated by Explicit Owner Approvals)
1. **Stage 11B (Code & Config Prep — Local Only, Free):**
   - Add `output: "standalone"`, root `firebase.json` + `apphosting.yaml`, same-origin Next.js API proxy (`/api/v1/[...path]` -> `API_UPSTREAM_URL`), Cloud Run `${PORT}` support + standalone migration entrypoint, `StorageBackend` (`Local` + `GCS`), `/api/v1/ready`, JSON structured logger, Private Beta invite-only guard, and CI/CD WIF deploy workflow template + complete operator docs (`docs/deployment/*`). Validate locally with `dev-check.ps1` + Playwright E2E.
2. **Stage 11C (Controlled Cloud Staging Provisioning — Requires Billing Approval):**
   - Owner creates Firebase/GCP project (`codemind-ai`), enables Blaze + budget alerts, enables GCP APIs, creates Cloud SQL PG16 + `pgvector`, Storage bucket, Secret Manager secrets, Memorystore (if Celery Worker Pool selected) or Cloud Run Job, deploys `api` + `worker` + App Hosting staging, runs Playwright E2E + backup/restore drill against staging.
3. **Stage 11D (Private Beta Opening & Evaluation):**
   - Enable invitation-only beta accounts, record real cloud integration metrics & screenshots into `PHASE11_DEPLOYMENT_EVALUATION.md`, monitor logs/quotas/budgets.

### Rollback Strategy
* **Frontend (Firebase App Hosting):** One-click instant traffic rollout rollback in Firebase Console (`App Hosting -> Rollouts -> Roll back`) or `git revert` triggering CI rebuild on pinned branch.
* **Backend API & Worker (Cloud Run):** Cloud Run retains immutable revision history; run `gcloud run services update-traffic codemind-api --to-revisions=<PREVIOUS_REV>=100` (instant traffic shift, zero rebuild) and equivalent worker pool revision pin.
* **Database (Cloud SQL PostgreSQL):** Policy enforces backward-compatible Alembic migrations (`expand-and-contract`), pre-migration on-demand Cloud SQL snapshot (`gcloud sql backups create`), and `alembic downgrade -1` or PITR restore to exact timestamp if schema rollback is required.
