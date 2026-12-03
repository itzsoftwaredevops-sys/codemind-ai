# CODEMIND AI — Living Architecture Summary

> Authoritative detailed specifications live in [`docs/architecture/SYSTEM_ARCHITECTURE.md`](./docs/architecture/SYSTEM_ARCHITECTURE.md), [`docs/architecture/DATABASE_DESIGN.md`](./docs/architecture/DATABASE_DESIGN.md), and [`docs/architecture/ADR.md`](./docs/architecture/ADR.md).

## Architectural Style

**Modular Monolith (`apps/api`) + Independent Background Workers (`apps/worker`) + Dedicated Frontend (`apps/web`)**, backed by **PostgreSQL (with `pgvector`)** and **Redis**.

## Implemented State (Through Phase 4)

- **Language Adapters (`packages/language-adapters`):** `PythonAdapter` (Python `ast` + Tree-sitter fallback) and `JsTsAdapter` (Tree-sitter JS/TS/TSX).
- **Analysis Core (`packages/analysis-core`):**
  - `ingestion.*`: Hardened ZIP extraction, file indexing, language/framework detection, GitHub REST connector.
  - `static_analysis.*`: Manifest dependency parsing, NetworkX internal import graph, measured complexity/LOC/duplication + heuristic maintainability, AST-backed architecture nodes/edges.
  - `security.*`: Controlled `SemgrepScannerAdapter` & `OsvScannerAdapter` subprocess wrappers, secret redaction, `CUSTOM_RULE` static checks, and `build_technical_debt_register`.
- **Backend & Worker (`apps/api`, `apps/worker`):**
  - Migrations `0001_phase1` through `0004_phase4` covering identity/RBAC/workspaces/projects, repositories/runs/files, architecture/dependencies/quality, and security findings/technical debt.
  - Worker pipeline executes `INGEST` -> `PARSE` -> `SECURITY` stages sequentially with per-stage progress persistence.
- **Frontend (`apps/web`, `packages/shared`, `packages/ui`):** Next.js 15 App Router console covering landing, auth, workspaces, projects, explorer, dependencies, code quality, security findings triage, and technical debt register.
- **Pending Future Phases:** React Flow interactive graphs + API/DB schema extraction (Phase 5), and `packages/ai-core` (Phase 6).
