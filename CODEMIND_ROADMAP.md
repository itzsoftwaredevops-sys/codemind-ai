# CODEMIND AI — Project Roadmap

**Tagline:** *"Understand. Analyze. Visualize. Secure. Modernize."*

## Phase Overview

| Phase | Title | Status | Gate |
| :--- | :--- | :--- | :--- |
| Phase 0 | Project Discovery & Foundation | `COMPLETE` | Structure, docs, Docker/CI config, smoke tests |
| Phase 1 | Frontend, Authentication & Workspace | `COMPLETE` | Auth, RBAC, Workspaces, Projects, Landing & Shell UI |
| Phase 2 | Repository Ingestion | `COMPLETE` (awaiting Phase 3 auth) | Secure ZIP upload, GitHub connector, indexing, Celery/worker jobs, Explorer UI |
| Phase 3 | Static Analysis Engine | `NOT_STARTED` | Tree-sitter, Python AST, metrics, dependency graph |
| Phase 4 | Security & Technical Debt | `NOT_STARTED` | Semgrep, OSV-Scanner, normalized findings, debt register |
| Phase 5 | Architecture, API & Database Intelligence | `NOT_STARTED` | Interactive graphs, API route extraction, ER schema extraction |
| Phase 6 | AI Repository Copilot | `NOT_STARTED` | Multi-provider LLM, pgvector RAG, LangGraph, grounded citations |
| Phase 7 | Engineering Recommendations | `NOT_STARTED` | Refactoring, testing gaps, change-impact, modernization roadmap |
| Phase 8 | Reporting & Collaboration | `NOT_STARTED` | Web/PDF/MD reports, commit comparison, audit trails, sharing |
| Phase 9 | Research Evaluation & Production Readiness | `NOT_STARTED` | Benchmarks, P/R/F1 evaluation, security/perf testing, thesis docs |

## Phase 2 Checklist

- [x] Hardened ZIP archive validation & extraction (Zip Slip, symlinks, archive bomb & ratio guards, single root unwrap)
- [x] Normalized repository file indexing (`sha256`, size, line counts, binary detection, ignored directory pruning, manifest discovery)
- [x] Deterministic language & support-tier detection (`FULL`, `PARTIAL`, `DETECTED_ONLY`, `UNSUPPORTED`) and framework detection (JS/TS + Python)
- [x] GitHub REST connector with strict host validation (SSRF defense), branch/commit metadata, and zipball download
- [x] Celery worker (`apps/worker`) + clean `JOB_DISPATCH_MODE` adapter (`celery` via Redis or `inline` BackgroundTasks fallback)
- [x] Alembic migration `0002_phase2` (`repositories`, `repository_branches`, `repository_commits`, `analysis_runs`, `analysis_jobs`, `repository_files`, `detected_languages`)
- [x] Repository upload, GitHub inspect/connect, tree, content preview, and run status API endpoints + UI Explorer
