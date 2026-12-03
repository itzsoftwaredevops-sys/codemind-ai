# Backup & Recovery Procedure

---

## 1. Recovery Objectives (Private Beta Target)

| Asset | Backup Mechanism | RPO Target | RTO Target |
| :--- | :--- | :--- | :--- |
| **Cloud SQL PostgreSQL 16** | Automated daily snapshots + Point-in-Time Recovery (7-day WAL retention) | `< 15 minutes` (PITR) | `< 30 minutes` |
| **GCS Repository Snapshots** | Bucket versioning (optional) or re-upload / GitHub re-fetch | Per-run immutable prefix (`repos/<run_hex>/`) | `< 15 minutes` |
| **Memorystore Redis** | Ephemeral broker cache (`jobs` state is durable in PostgreSQL `analysis_runs`) | N/A | `< 5 minutes` |

---

## 2. Manual Logical Backup & Restore (Verified Tooling)

Logical backups use [`scripts/backup_postgres.sh`](../../scripts/backup_postgres.sh) and [`scripts/restore_postgres.sh`](../../scripts/restore_postgres.sh):

```bash
# Export gzipped custom-format backup
PGPASSWORD="<DB_PASS>" ./scripts/backup_postgres.sh ./backups/codemind_$(date +%Y%m%d).dump

# Restore to target database (non-destructive check recommended on staging clone first)
PGPASSWORD="<DB_PASS>" ./scripts/restore_postgres.sh ./backups/codemind_YYYYMMDD.dump
```

For Cloud SQL managed backups:

```bash
# Trigger on-demand backup before risky migrations
gcloud sql backups create --instance=codemind-pg-staging

# Clone instance to a PITR timestamp for safe verification
gcloud sql instances clone codemind-pg-staging codemind-pg-verify \
  --point-in-time="2026-12-03T15:00:00Z"
```

---

## 3. Restore Verification Drill

A backup is not verified until tested:
1. Restore latest dump into an isolated verification database or Cloud SQL clone.
2. Run `SELECT count(*) FROM users; SELECT count(*) FROM analysis_runs; SELECT extversion FROM pg_extension WHERE extname = 'vector';`.
3. Boot API against the verification DSN and confirm `GET /api/v1/ready` returns `200` (`database: ok`).
