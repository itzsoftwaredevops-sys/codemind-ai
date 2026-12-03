# Deployment Rollback Procedure

---

## 1. Frontend Rollback (Firebase App Hosting)

1. Identify the last healthy rollout revision in Firebase Console (**App Hosting -> codemind-web -> Rollouts**) or via CLI:
   ```bash
   firebase apphosting:rollouts:list --backend codemind-web
   ```
2. Trigger rollback by creating a rollout pointing to the last known-good commit SHA / Git tag, or revert the offending merge commit on the tracked branch.
3. Verify `GET https://<backend>.europe-west4.hosted.app/api/v1/ready` responds HTTP `200`.

---

## 2. Backend API Rollback (Cloud Run Service)

Cloud Run retains immutable revisions; traffic shifting takes seconds without rebuilding images:

```bash
# 1. List revisions
gcloud run revisions list \
  --service=codemind-api-staging \
  --region=europe-west4

# 2. Shift 100% traffic back to previous healthy revision
gcloud run services update-traffic codemind-api-staging \
  --region=europe-west4 \
  --to-revisions=<PREVIOUS_HEALTHY_REVISION>=100
```

---

## 3. Worker Pool Rollback (Cloud Run Worker Pool)

Re-deploy the Worker Pool pinned to the previous immutable `<GIT_SHA>` image digest in Artifact Registry:

```bash
gcloud beta run worker-pools deploy codemind-worker-staging \
  --image="europe-west4-docker.pkg.dev/<PROJECT_ID>/codemind-images/codemind-worker:<PREVIOUS_SHA>" \
  --region=europe-west4
```

---

## 4. Database Schema Rollback Policy

- Prefer **forward-compatible / additive Alembic migrations** (new nullable columns/tables) so rolling back an API/worker revision does not break the schema.
- Only run `alembic downgrade -1` if a migration caused an unrecoverable defect AND no production rows depend on the dropped columns — take an on-demand Cloud SQL backup first (`gcloud sql backups create`).
