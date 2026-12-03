# CODEMIND AI — Project Roadmap

**Tagline:** *"Understand. Analyze. Visualize. Secure. Modernize."*

## Phase Overview

| Phase | Title | Status | Gate |
| :--- | :--- | :--- | :--- |
| Phase 0 | Project Discovery & Foundation | `COMPLETE` | Structure, docs, Docker/CI config, smoke tests |
| Phase 1 | Frontend, Authentication & Workspace | `COMPLETE` | Auth, RBAC, Workspaces, Projects, Landing & Shell UI |
| Phase 2 | Repository Ingestion | `COMPLETE` | Secure ZIP upload, GitHub connector, indexing, Celery/worker jobs, Explorer UI |
| Phase 3 | Static Analysis Engine | `COMPLETE` | Tree-sitter, Python AST, NetworkX dependency graph, complexity/duplication metrics |
| Phase 4 | Security & Technical Debt | `COMPLETE` | Semgrep/OSV/CustomRule adapters, redaction, triage, technical debt register |
| Phase 5 | Architecture, API & Database Intelligence | `COMPLETE` (awaiting Phase 6 auth) | Interactive graphs, API route extraction, ER schema extraction |
| Phase 6 | AI Repository Copilot | `NOT_STARTED` | Multi-provider LLM, pgvector RAG, LangGraph, grounded citations |
| Phase 7 | Engineering Recommendations | `NOT_STARTED` | Refactoring, testing gaps, change-impact, modernization roadmap |
| Phase 8 | Reporting & Collaboration | `NOT_STARTED` | Web/PDF/MD reports, commit comparison, audit trails, sharing |
| Phase 9 | Research Evaluation & Production Readiness | `NOT_STARTED` | Benchmarks, P/R/F1 evaluation, security/perf testing, thesis docs |

## Phase 4 Checklist

- [x] Controlled `SemgrepScannerAdapter` & `OsvScannerAdapter` subprocess wrappers (`shell=False`, timeout, explicit `TOOL_UNAVAILABLE`/`ERROR` coverage tracking)
- [x] Deterministic `CUSTOM_RULE` AST & secret hygiene scanner with `redact_sensitive_snippet` masking
- [x] Prioritized Technical Debt register (`build_technical_debt_register`) with explicit `is_estimate = True` effort ranges
- [x] Alembic migration `0004_phase4` (`security_findings`, `technical_debt_items`) + worker `SECURITY` stage
- [x] REST endpoints `/api/v1/analysis-runs/{run_id}/security`, `/api/v1/security-findings/{finding_id}`, and `/api/v1/analysis-runs/{run_id}/technical-debt`
- [x] Security Findings triage UI & Technical Debt Register UI (`/security`, `/technical-debt`, `/analysis/[runId]/*`)

## Phase 5 Checklist

- [x] Deterministic API endpoint extractor (`extract_api_endpoints`) for FastAPI, Flask, Django, Express, NestJS, and Next.js App Router with confidence scores and OpenAPI 3.1 + Markdown doc generators
- [x] Deterministic Database schema & ER relationship extractor (`extract_database_schema`) for SQLAlchemy ORM, Prisma, and SQL DDL distinguishing declared foreign keys (`is_declared = True`) vs heuristic inferences (`is_declared = False`)
- [x] Alembic migration `0005_phase5` (`api_endpoints`, `database_entities`, `database_relationships`, `documentation_records`) + worker `API_DB` stage
- [x] REST endpoints `/api/v1/analysis-runs/{run_id}/architecture`, `/api-endpoints`, `/api-endpoints/export`, and `/database-schema`
- [x] Interactive React Flow (`@xyflow/react`) Architecture Diagram & Database ER Diagram canvases + API Intelligence Explorer UI (`/architecture`, `/api-intelligence`, `/database-schema`, `/analysis/[runId]/*`)
