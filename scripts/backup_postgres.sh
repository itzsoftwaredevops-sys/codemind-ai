#!/usr/bin/env bash
set -euo pipefail

# Timestamped PostgreSQL custom-format backup for CODEMIND AI
BACKUP_DIR="${1:-./backups}"
CONTAINER_NAME="${POSTGRES_CONTAINER:-codemind-postgres}"
DB_NAME="${POSTGRES_DB:-codemind}"
DB_USER="${POSTGRES_USER:-codemind}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_FILE="${BACKUP_DIR}/codemind_${STAMP}.dump"

mkdir -p "${BACKUP_DIR}"
docker exec "${CONTAINER_NAME}" pg_dump -U "${DB_USER}" -d "${DB_NAME}" -Fc --no-owner > "${OUT_FILE}"
echo "Backup written: ${OUT_FILE}"
