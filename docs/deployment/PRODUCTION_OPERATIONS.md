# Production Operations & Monitoring Runbook

---

## 1. Health & Readiness Endpoints

| Endpoint | Purpose | Checks Performed | Status Codes |
| :--- | :--- | :--- | :--- |
| `GET /api/v1/health` | Liveness check | Database `SELECT 1` | `200` (`healthy` or `degraded`) |
| `GET /api/v1/ready` | Traffic readiness probe | Database `SELECT 1`, Redis TCP (`required` if `JOB_DISPATCH_MODE=celery`), Storage (`GCS_BUCKET_NAME` non-empty when `STORAGE_BACKEND=gcs`) | `200` (`ready`) / `503` (`not_ready`) |

Configure Cloud Run startup and readiness probes to target **`GET /api/v1/ready`**.

---

## 2. Structured Cloud Logging

When `APP_LOG_FORMAT=json` is configured ([`logging.py`](../../apps/api/src/codemind_api/core/logging.py)):
- Every log record emits one JSON object per line to `stdout` with `severity`, `logger`, `message`, `timestamp`, and `exception` (on tracebacks).
- Filter API errors in Cloud Logging:
  ```text
  resource.type="cloud_run_revision"
  resource.labels.service_name="codemind-api-staging"
  jsonPayload.severity="ERROR"
  ```
- Filter worker task failures (`codemind_worker.tasks`):
  ```text
  jsonPayload.logger="codemind_worker.tasks"
  jsonPayload.severity=("WARNING" OR "ERROR")
  ```

---

## 3. Celery Worker Pool Operations

- **Concurrency & Prefetch:** `celery_app.py` enforces `task_acks_late=True` and `worker_prefetch_multiplier=1` so long Semgrep/OSV/AST runs are not prefetched behind stuck tasks and recover cleanly on worker restart (`_reset_run_artifacts`).
- **Permanent vs Transient Errors:** `ArchiveSecurityError`, `GitHubConnectorError`, and `StorageBackendError` fail cleanly without retry (`FAILED` run status); transient exceptions retry up to `max_retries=3` (`default_retry_delay=15` seconds).
- **Diagnostics Endpoint:** Super-admin inspection endpoint `GET /api/v1/admin/jobs` exposes active, queued, and failed `analysis_jobs` rows directly in PostgreSQL.

---

## 4. Storage Lifecycle & Cost Hygiene

- Temporary ZIP archives uploaded to `gs://<bucket>/archives/<run_hex>_upload.zip` are deleted by [`tasks.py`](../../apps/worker/src/codemind_worker/tasks.py) / [`ingestion_pipeline.py`](../../apps/worker/src/codemind_worker/ingestion_pipeline.py) once extraction finishes (or on permanent failure).
- Apply a **30-day GCS Object Lifecycle rule** deleting stale objects under `archives/` as a safety net against killed worker pods.
- Configure **GCP Billing Budget Alerts** at `50%`, `80%`, and `100%` of the monthly private-beta cap before launching Stage 11C.
