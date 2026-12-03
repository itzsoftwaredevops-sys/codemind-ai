#!/usr/bin/env bash
set -euo pipefail

# Restore CODEMIND AI PostgreSQL backup from custom-format dump
if [ "$#" -lt 1 ]; then
  echo "Usage: $0 <path-to-backup.dump>" >&2
  exit 1
fi

DUMP_FILE="$1"
CONTAINER_NAME="${POSTGRES_CONTAINER:-codemind-postgres}"
DB_NAME="${POSTGRES_DB:-codemind}"
DB_USER="${POSTGRES_USER:-codemind}"

if [ ! -f "${DUMP_FILE}" ]; then
  echo "Backup file not found: ${DUMP_FILE}" >&2
  exit 1
fi

docker exec -i "${CONTAINER_NAME}" pg_restore -U "${DB_USER}" -d "${DB_NAME}" --clean --if-exists --no-owner < "${DUMP_FILE}"
echo "Restore complete from: ${DUMP_FILE}"
