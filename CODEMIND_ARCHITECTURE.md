# CODEMIND AI — Living Architecture Summary

> Authoritative detailed specifications live in [`docs/architecture/SYSTEM_ARCHITECTURE.md`](./docs/architecture/SYSTEM_ARCHITECTURE.md), [`docs/architecture/DATABASE_DESIGN.md`](./docs/architecture/DATABASE_DESIGN.md), and [`docs/architecture/ADR.md`](./docs/architecture/ADR.md).

## Architectural Style

**Modular Monolith (`apps/api`) + Independent Background Workers (`apps/worker`) + Dedicated Frontend (`apps/web`)**, backed by **PostgreSQL (with `pgvector`)** and **Redis**.

## Implemented State (Through Phase 3)

- **Language Adapters (`packages/language-adapters`):** `AdapterRegistry` dispatching to `PythonAdapter` (Python `ast` + Tree-sitter fallback) and `JsTsAdapter` (Tree-sitter JS/TS/TSX).
- **Analysis Core (`packages/analysis-core`):**
  - `ingestion.*`: Safe ZIP extraction, file indexing, language/support-tier detection, framework detection, GitHub REST connector.
  - `static_analysis.*`: Manifest dependency parsing, NetworkX internal import graph (cycles, DAG depth, coupling), measured complexity/LOC/duplication + heuristic maintainability, and AST-backed architectural node/edge extraction.
- **Backend & Worker (`apps/api`, `apps/worker`):**
  - Phase 1 Identity, Sessions, CSRF, RBAC, Workspaces, Projects, Audit Logs (`0001_phase1`).
  - Phase 2 Repository Ingestion, Explorer & Run Tracking (`0002_phase2`).
  - Phase 3 Static Analysis `PARSE` stage & `/analysis-runs/{run_id}/dependencies` + `/quality` endpoints (`0003_phase3`).
- **Frontend (`apps/web`, `packages/shared`, `packages/ui`):** Next.js 15 App Router console including landing, auth, workspaces, projects, ZIP/GitHub ingestion, `/explorer`, `/repositories/[repoId]`, `/dependencies`, `/quality`, and `/analysis/[runId]/*`.
- **Pending Future Phases:** Semgrep/OSV-Scanner (Phase 4), React Flow interactive graphs + API/DB schema extraction (Phase 5), and `packages/ai-core` (Phase 6).
