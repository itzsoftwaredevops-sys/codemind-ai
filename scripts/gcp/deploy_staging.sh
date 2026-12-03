#!/usr/bin/env bash
set -euo pipefail

# Stage 11C helper script for deploying CODEMIND AI to Google Cloud Run (europe-west4).
# Requires explicit authorization, an initialized GCP project, Secret Manager entries, and VPC.

GCP_PROJECT_ID="${GCP_PROJECT_ID:?Set GCP_PROJECT_ID before executing}"
GCP_REGION="${GCP_REGION:-europe-west4}"
ENVIRONMENT="${ENVIRONMENT:-staging}"
AR_REPO="${AR_REPO:-codemind-images}"
VPC_NETWORK="${VPC_NETWORK:-default}"
VPC_SUBNET="${VPC_SUBNET:-default}"
TAG="${IMAGE_TAG:-$(git rev-parse --short HEAD)}"
IMAGE_BASE="${GCP_REGION}-docker.pkg.dev/${GCP_PROJECT_ID}/${AR_REPO}"

echo "==> Building API & Worker images for ${GCP_PROJECT_ID} (${GCP_REGION}) @ ${TAG}"
gcloud auth configure-docker "${GCP_REGION}-docker.pkg.dev" --quiet --project="${GCP_PROJECT_ID}"
docker build -f infrastructure/docker/api.Dockerfile -t "${IMAGE_BASE}/codemind-api:${TAG}" .
docker build -f infrastructure/docker/worker.Dockerfile -t "${IMAGE_BASE}/codemind-worker:${TAG}" .
docker push "${IMAGE_BASE}/codemind-api:${TAG}"
docker push "${IMAGE_BASE}/codemind-worker:${TAG}"

echo "==> Running Alembic migration job"
gcloud run jobs deploy "codemind-migrate-${ENVIRONMENT}" \
  --project="${GCP_PROJECT_ID}" \
  --image="${IMAGE_BASE}/codemind-api:${TAG}" \
  --region="${GCP_REGION}" \
  --command="sh,-c,alembic upgrade head" \
  --set-secrets="DATABASE_URL=codemind-database-url-${ENVIRONMENT}:latest" \
  --network="${VPC_NETWORK}" \
  --subnet="${VPC_SUBNET}" \
  --vpc-egress=private-ranges-only

gcloud run jobs execute "codemind-migrate-${ENVIRONMENT}" \
  --project="${GCP_PROJECT_ID}" \
  --region="${GCP_REGION}" \
  --wait

echo "==> Deploying Cloud Run API service"
gcloud run deploy "codemind-api-${ENVIRONMENT}" \
  --project="${GCP_PROJECT_ID}" \
  --image="${IMAGE_BASE}/codemind-api:${TAG}" \
  --region="${GCP_REGION}" \
  --platform=managed \
  --cpu=1 --memory=1Gi \
  --min-instances=0 --max-instances=5 \
  --timeout=120 \
  --network="${VPC_NETWORK}" \
  --subnet="${VPC_SUBNET}" \
  --vpc-egress=private-ranges-only \
  --set-env-vars="APP_ENV=production,APP_LOG_FORMAT=json,COOKIE_SECURE=true,COOKIE_SAMESITE=lax,STORAGE_BACKEND=gcs,JOB_DISPATCH_MODE=celery,SKIP_MIGRATIONS_ON_BOOT=true,INVITE_ONLY_REGISTRATION=true" \
  --set-secrets="DATABASE_URL=codemind-database-url-${ENVIRONMENT}:latest,REDIS_URL=codemind-redis-url-${ENVIRONMENT}:latest,JWT_SECRET_KEY=codemind-jwt-secret-${ENVIRONMENT}:latest,APP_ENCRYPTION_KEY=codemind-encryption-key-${ENVIRONMENT}:latest,BETA_INVITE_CODES=codemind-beta-invites-${ENVIRONMENT}:latest,GCS_BUCKET_NAME=codemind-gcs-bucket-${ENVIRONMENT}:latest"

echo "==> Deploying Cloud Run Worker Pool"
gcloud beta run worker-pools deploy "codemind-worker-${ENVIRONMENT}" \
  --project="${GCP_PROJECT_ID}" \
  --image="${IMAGE_BASE}/codemind-worker:${TAG}" \
  --region="${GCP_REGION}" \
  --cpu=2 --memory=2Gi \
  --instances=1 \
  --network="${VPC_NETWORK}" \
  --subnet="${VPC_SUBNET}" \
  --vpc-egress=private-ranges-only \
  --set-env-vars="APP_ENV=production,APP_LOG_FORMAT=json,STORAGE_BACKEND=gcs" \
  --set-secrets="DATABASE_URL=codemind-database-url-${ENVIRONMENT}:latest,REDIS_URL=codemind-redis-url-${ENVIRONMENT}:latest,CELERY_BROKER_URL=codemind-celery-broker-${ENVIRONMENT}:latest,CELERY_RESULT_BACKEND=codemind-celery-backend-${ENVIRONMENT}:latest,APP_ENCRYPTION_KEY=codemind-encryption-key-${ENVIRONMENT}:latest,GCS_BUCKET_NAME=codemind-gcs-bucket-${ENVIRONMENT}:latest"

API_URL="$(gcloud run services describe "codemind-api-${ENVIRONMENT}" --project="${GCP_PROJECT_ID}" --region="${GCP_REGION}" --format='value(status.url)')"
echo "==> Deployed API URL: ${API_URL}"
curl -fsS "${API_URL}/api/v1/ready" && echo ""
