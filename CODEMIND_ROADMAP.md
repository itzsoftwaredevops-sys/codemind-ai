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
| Phase 5 | Architecture, API & Database Intelligence | `COMPLETE` | Interactive graphs, API route extraction, ER schema extraction |
| Phase 6 | AI Repository Copilot | `COMPLETE` | Multi-provider LLM, pgvector RAG, LangGraph, grounded citations |
| Phase 7 | Engineering Recommendations | `COMPLETE` | Refactoring, testing gaps, change-impact, modernization roadmap |
| Phase 8 | Reporting & Collaboration | `COMPLETE` | Web/PDF/MD reports, commit comparison, audit trails, sharing |
| Phase 9 | Research Evaluation & Production Readiness | `COMPLETE` | Benchmarks, P/R/F1 evaluation, security/perf testing, thesis docs |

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

## Phase 6 Checklist

- [x] Provider-independent LLM adapters (`GeminiProvider`, `ClaudeProvider`, `OpenAIProvider`) in `packages/ai-core` plus `LOCAL_EXTRACTIVE` no-egress mode
- [x] AST/symbol-aware repository code chunker with secret redaction and 1536-d vector embeddings (`EmbeddingVector`: `pgvector` on PostgreSQL, JSON on SQLite)
- [x] LangGraph `StateGraph` Copilot pipeline (`run_copilot_agent`) with system/data prompt fencing, privacy egress enforcement, and repository-bounded citation verification
- [x] Alembic migration `0006_phase6` (`provider_configurations`, `code_embeddings`, `ai_conversations`, `ai_messages`) + Fernet encryption (`APP_ENCRYPTION_KEY`) + worker `EMBED` stage
- [x] REST endpoints `/api/v1/workspaces/{id}/ai-config`, `/projects/{id}/conversations`, and `/conversations/{id}/messages` with owner-only egress RBAC and token usage tracking
- [x] Interactive Copilot Q&A chat UI (`/copilot`, `/analysis/[runId]/copilot`) and Workspace AI privacy & encrypted key settings (`/workspaces/[workspaceId]`)

## Phase 7 Checklist

- [x] Evidence-backed Refactoring Recommendation engine (`generate_refactoring_recommendations`) covering complexity, cycles, high coupling, duplication, and security hardening
- [x] Testing Gap detector & framework-appropriate starter test scaffold generator (`generate_testing_recommendations`) with symbol-accurate coverage checks
- [x] Static & heuristic Change-Impact blast radius analyzer (`analyze_change_impact`) computing direct/transitive dependents, impacted API routes, security context, and test targets
- [x] 4-wave Modernization Roadmap builder (`build_modernization_roadmap`) with heuristic planning estimates (`is_estimate = True`) and Markdown export
- [x] Alembic migration `0007_phase7` (`refactoring_recommendations`, `test_recommendations`), worker persistence, REST endpoints, and interactive 4-tab Modernization UI (`/recommendations`, `/analysis/[runId]/recommendations`)

## Phase 8 Checklist

- [x] 13-section engineering assessment report engine (`build_assessment_report_data`) with Web, Markdown (`.md`), and binary multi-page PDF (`fpdf2`) exporters
- [x] Cross-commit / cross-run snapshot comparison engine (`compare_analysis_snapshots`) diffing added/modified/removed files, metrics, dependencies, and resolved vs new security fingerprints
- [x] Alembic migration `0008_phase8` (`reports`), worker `REPORT` pipeline stage, and endpoints `/api/v1/analysis-runs/{id}/reports`, `/reports/{id}/export`, `/projects/{id}/history/compare`, `/workspaces/{id}/audit-logs`, `/admin/audit-logs`, `/admin/jobs`
- [x] Workspace collaboration (`DELETE /workspaces/{id}/members/{uid}`, Workspace Audit Trail viewer) and Web/PDF/MD Reports + Snapshot Comparison UI (`/reports`, `/analysis/[runId]/reports`, `/projects/[projectId]/compare`)

## Phase 9 Checklist

- [x] Labeled ground-truth benchmark repositories (`py_fastapi_service`, `ts_express_prisma`, `js_mixed_controls`) under `tests/benchmarks/`
- [x] Reproducible empirical benchmark runner (`scripts/run_benchmarks.py`) computing RQ1–RQ3 Precision/Recall/F1, citation validity, hallucination rejection, and stage latency (`docs/research/evidence/benchmark_results_phase9.json`)
- [x] Empirical B.Sc. thesis evaluation summary (`docs/research/PHASE9_EVALUATION_REPORT.md`) & research log update (`CODEMIND_RESEARCH_LOG.md`)
- [x] Dockerfiles updated to install `packages/ai-core`, production hardening test (`tests/integration/test_phase9_security_and_benchmarks.py`), and `docs/development/PRODUCTION_DEPLOYMENT.md`
