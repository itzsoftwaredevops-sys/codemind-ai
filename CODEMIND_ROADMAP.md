# CODEMIND AI — Project Roadmap

**Tagline:** *"Understand. Analyze. Visualize. Secure. Modernize."*

## Phase Overview

| Phase | Title | Status | Gate |
| :--- | :--- | :--- | :--- |
| Phase 0 | Project Discovery & Foundation | `COMPLETE` | Structure, docs, Docker/CI config, smoke tests |
| Phase 1 | Frontend, Authentication & Workspace | `COMPLETE` | Auth, RBAC, Workspaces, Projects, Landing & Shell UI |
| Phase 2 | Repository Ingestion | `COMPLETE` | Secure ZIP upload, GitHub connector, indexing, Celery/worker jobs, Explorer UI |
| Phase 3 | Static Analysis Engine | `COMPLETE` | Tree-sitter, Python AST, NetworkX dependency graph, complexity/duplication metrics |
| Phase 4 | Security & Technical Debt | `COMPLETE` (awaiting Phase 5 auth) | Semgrep/OSV/CustomRule adapters, redaction, triage, technical debt register |
| Phase 5 | Architecture, API & Database Intelligence | `NOT_STARTED` | Interactive graphs, API route extraction, ER schema extraction |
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
