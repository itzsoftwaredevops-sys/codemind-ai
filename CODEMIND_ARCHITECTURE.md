# CODEMIND AI — Living Architecture Summary

> Authoritative detailed specifications live in [`docs/architecture/SYSTEM_ARCHITECTURE.md`](./docs/architecture/SYSTEM_ARCHITECTURE.md), [`docs/architecture/DATABASE_DESIGN.md`](./docs/architecture/DATABASE_DESIGN.md), and [`docs/architecture/ADR.md`](./docs/architecture/ADR.md).

## Architectural Style

**Modular Monolith (`apps/api`) + Independent Background Workers (`apps/worker`) + Dedicated Frontend (`apps/web`)**, backed by **PostgreSQL (with `pgvector`)** and **Redis**.

## Implemented State (Through Phase 2)

- **Backend Modular Monolith (`apps/api`):**
  - Phase 1 Identity, Sessions, CSRF double-submit validation, RBAC (`VIEWER` < `DEVELOPER` < `ADMIN` < `WORKSPACE_OWNER` < `SUPER_ADMIN`), Workspaces, Projects, Audit Logs.
  - Phase 2 Repository Ingestion & Explorer APIs (`/projects/{id}/repositories/*`, `/github/inspect`, `/repositories/{id}/*`, `/analysis-runs/{id}`), backed by `0002_phase2` tables.
  - Clean `JobDispatcher` boundary (`JOB_DISPATCH_MODE=auto|celery|inline`) routing to Celery when Redis is reachable and falling back to FastAPI `BackgroundTasks` locally when Redis is unavailable.
- **Ingestion Engine (`packages/analysis-core`):**
  - `analysis_core.ingestion.archive`: Safe ZIP extraction with Zip Slip, symlink, and archive bomb protections.
  - `analysis_core.ingestion.indexer`: SHA-256 hashing, binary detection, ignored-directory pruning, and manifest discovery.
  - `analysis_core.ingestion.language_detector` & `framework_detector`: Support-tier classification and evidence-backed framework detection.
  - `analysis_core.ingestion.github_connector`: Read-only GitHub REST API v3 client with strict `github.com` host validation.
- **Worker (`apps/worker`):** Celery app (`codemind_worker.celery_app`), retry-enabled ingestion task (`codemind.ingest_repository`), and shared `execute_ingestion_run` pipeline.
- **Frontend (`apps/web`, `packages/shared`, `packages/ui`):** Next.js 15 App Router console including landing, auth, workspaces, projects, ZIP/GitHub ingestion controls, live run polling, `/explorer`, and `/repositories/[repoId]` code viewer.
- **Pending Future Phases:** `packages/language-adapters` (Tree-sitter/Python AST in Phase 3), Semgrep/OSV-Scanner (Phase 4), React Flow Architecture/API/DB graphs (Phase 5), and `packages/ai-core` (Phase 6).
