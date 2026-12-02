# CODEMIND AI — Project Roadmap

**Tagline:** *"Understand. Analyze. Visualize. Secure. Modernize."*

## Phase Overview

| Phase | Title | Status | Gate |
| :--- | :--- | :--- | :--- |
| Phase 0 | Project Discovery & Foundation | `COMPLETE` | Structure, docs, Docker/CI config, smoke tests |
| Phase 1 | Frontend, Authentication & Workspace | `COMPLETE` | Auth, RBAC, Workspaces, Projects, Landing & Shell UI |
| Phase 2 | Repository Ingestion | `COMPLETE` | Secure ZIP upload, GitHub connector, indexing, Celery/worker jobs, Explorer UI |
| Phase 3 | Static Analysis Engine | `COMPLETE` (awaiting Phase 4 auth) | Tree-sitter, Python AST, NetworkX dependency graph, complexity/duplication metrics |
| Phase 4 | Security & Technical Debt | `NOT_STARTED` | Semgrep, OSV-Scanner, normalized findings, debt register |
| Phase 5 | Architecture, API & Database Intelligence | `NOT_STARTED` | Interactive graphs, API route extraction, ER schema extraction |
| Phase 6 | AI Repository Copilot | `NOT_STARTED` | Multi-provider LLM, pgvector RAG, LangGraph, grounded citations |
| Phase 7 | Engineering Recommendations | `NOT_STARTED` | Refactoring, testing gaps, change-impact, modernization roadmap |
| Phase 8 | Reporting & Collaboration | `NOT_STARTED` | Web/PDF/MD reports, commit comparison, audit trails, sharing |
| Phase 9 | Research Evaluation & Production Readiness | `NOT_STARTED` | Benchmarks, P/R/F1 evaluation, security/perf testing, thesis docs |

## Phase 3 Checklist

- [x] `packages/language-adapters`: `PythonAdapter` (Python `ast` + Tree-sitter syntax fallback) and `JsTsAdapter` (Tree-sitter JS/TS/TSX) + `AdapterRegistry`
- [x] `packages/analysis-core`: `analyze_dependencies` (manifest parsing + NetworkX `DiGraph` cycles, depth, coupling, unused candidates), `analyze_quality_metrics` (LOC, SLOC, cyclomatic complexity, nesting, 6-line normalized duplication, heuristic maintainability), and `extract_architecture` (evidence-backed nodes & edges)
- [x] Alembic migration `0003_phase3` (`architecture_nodes`, `architecture_edges`, `dependencies`, `quality_metrics`)
- [x] Worker `PARSE` stage persisted alongside `INGEST`
- [x] REST endpoints `/api/v1/analysis-runs/{run_id}/dependencies` and `/api/v1/analysis-runs/{run_id}/quality`
- [x] Fixture repositories (`tests/fixtures/python_sample`, `tests/fixtures/ts_js_sample`) + unit/integration tests
- [x] Frontend Dependencies & Code Quality intelligence pages (`/dependencies`, `/quality`, `/analysis/[runId]/dependencies`, `/analysis/[runId]/quality`)
