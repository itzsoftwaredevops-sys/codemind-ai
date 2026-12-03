# Google Cloud Deployment Guide (`europe-west4`)

This guide covers provisioning and deploying CODEMIND AI backend infrastructure onto Google Cloud Platform in **`europe-west4` (Netherlands)**.

> **Authorization Notice:** Do not provision billable GCP services (Cloud SQL, Memorystore, Artifact Registry, Secret Manager, Cloud Run) without explicit owner budget authorization.

---

## 1. Topology Summary

| Component | GCP Service | Sizing (Private Beta) | Notes |
| :--- | :--- | :--- | :--- |
| **Web Frontend** | Firebase App Hosting | 1 vCPU, 512 MiB, `min=0` | `rootDir: "."`, `/api/v1` proxy |
| **FastAPI API** | Cloud Run Service | 1 vCPU, 1 GiB, `min=0` (`1` for warm SLA) | `SKIP_MIGRATIONS_ON_BOOT=true`, `/api/v1/ready` |
| **Celery Worker** | Cloud Run Worker Pool | 2 vCPU, 2 GiB, `instances=1` | Bundles `Semgrep` + `OSV-Scanner` (`worker.Dockerfile`) |
| **DB Migrations** | Cloud Run Job | 1 vCPU, 512 MiB | Runs `alembic upgrade head` pre-rollout |
| **Database** | Cloud SQL PostgreSQL 16 | `db-g1-small` or `db-f1-micro` | Private IP (`pgvector` `CREATE EXTENSION IF NOT EXISTS vector;`) |
| **Broker / Cache** | Memorystore for Redis | Basic Tier, 1 GiB | Private VPC (`REDIS_URL` + Celery `/1`, `/2`) |
| **Repo Snapshots** | Cloud Storage (GCS) | Standard (`europe-west4`) | Uniform bucket-level access, 30-day lifecycle on `archives/` |
| **Secrets** | Secret Manager | Per-secret replication | Zero secrets in images or Git |

---

## 2. Networking (Direct VPC Egress)

Cloud SQL private IP and Memorystore Redis require VPC connectivity from Cloud Run Services, Jobs, and Worker Pools:

- Configure a VPC network and subnet in `europe-west4` with Private Services Access (`/24` range) for Cloud SQL and Memorystore.
- Attach `--network=<VPC>` `--subnet=<SUBNET>` `--vpc-egress=private-ranges-only` on:
  - `codemind-migrate-staging` (Cloud Run Job)
  - `codemind-api-staging` (Cloud Run Service)
  - `codemind-worker-staging` (Cloud Run Worker Pool)

Using `private-ranges-only` routes RFC-1918 traffic (PostgreSQL + Redis) privately while permitting external HTTPS egress directly for GitHub REST ingestion and opt-in LLM calls without extra NAT charges where public IP egress is enabled, or configure Cloud NAT for static outbound IPs if required.

---

## 3. Artifact & Storage Setup

1. Create Artifact Registry Docker repository in `europe-west4`:
   ```bash
   gcloud artifacts repositories create codemind-images \
     --repository-format=docker \
     --location=europe-west4
   ```
2. Create uniform-access GCS bucket for repository ZIP handoff & snapshots:
   ```bash
   gcloud storage buckets create gs://<PROJECT_ID>-codemind-staging \
     --location=europe-west4 \
     --uniform-bucket-level-access \
     --public-access-prevention
   ```
3. Grant runtime service account `roles/storage.objectAdmin` (bucket-scoped), `roles/cloudsql.client`, and `roles/secretmanager.secretAccessor`.

---

## 4. Deployment Workflow

Manual CI/CD deployment is templated in [`.github/workflows/deploy-gcp-staging.yml`](../../.github/workflows/deploy-gcp-staging.yml) (using keyless OIDC Workload Identity Federation) and shell automation in [`scripts/gcp/deploy_staging.sh`](../../scripts/gcp/deploy_staging.sh).

Deployment sequence:
1. Build and push `api.Dockerfile` and `worker.Dockerfile`.
2. Execute `codemind-migrate-staging` Cloud Run Job (`alembic upgrade head`).
3. Deploy Cloud Run API Service (`codemind-api-staging`).
4. Verify `GET /api/v1/ready` returns HTTP `200` (`database: ok`, `redis: ok`, `storage: ok`).
5. Deploy Cloud Run Worker Pool (`codemind-worker-staging`).
6. Bind `API_UPSTREAM_URL` secret in Firebase App Hosting and trigger App Hosting rollout.
