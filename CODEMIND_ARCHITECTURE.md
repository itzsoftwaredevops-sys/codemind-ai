# CODEMIND AI — Living Architecture Summary

> Authoritative detailed specifications live in [`docs/architecture/SYSTEM_ARCHITECTURE.md`](./docs/architecture/SYSTEM_ARCHITECTURE.md), [`docs/architecture/DATABASE_DESIGN.md`](./docs/architecture/DATABASE_DESIGN.md), and [`docs/architecture/ADR.md`](./docs/architecture/ADR.md).

## Architectural Style

**Modular Monolith (`apps/api`) + Independent Background Workers (`apps/worker`) + Dedicated Frontend (`apps/web`)**, backed by **PostgreSQL (with `pgvector`)** and **Redis**.

## Implemented State (Through Phase 9 — Platform Complete)

- **Language Adapters (`packages/language-adapters`):** `PythonAdapter` (Python `ast` + Tree-sitter fallback) and `JsTsAdapter` (Tree-sitter JS/TS/TSX).
- **Analysis Core (`packages/analysis-core`):**
  - `ingestion.*`: Hardened ZIP extraction, file indexing, language/framework detection, GitHub REST connector.
  - `static_analysis.*`: Manifest dependency parsing, NetworkX internal import graph, measured complexity/LOC/duplication + heuristic maintainability, AST-backed architecture nodes/edges.
  - `security.*`: Controlled `SemgrepScannerAdapter` & `OsvScannerAdapter` subprocess wrappers, secret redaction, `CUSTOM_RULE` static checks, and `build_technical_debt_register`.
  - `intelligence.*`: Multi-framework API endpoint extraction (`extract_api_endpoints`, OpenAPI 3.1 & Markdown generators) and DB schema extraction (`extract_database_schema`, declared vs heuristic FK classification).
  - `recommendations.*`: Evidence-backed refactoring suggestions, symbol-accurate testing gap scaffolds, NetworkX reverse-dependency change-impact analysis, and 4-wave modernization roadmap builder.
  - `reporting.*`: 13-section engineering assessment report engine (Web JSON, Markdown, and binary PDF via `fpdf2`) and cross-commit snapshot diffing (`compare_analysis_snapshots`).
- **AI Core (`packages/ai-core`):**
  - `embeddings`: AST/symbol-aligned source chunker with secret redaction, 1536-d normalized feature-hash embeddings, and hybrid cosine + lexical retrieval.
  - `providers`: Provider-independent `GeminiProvider`, `ClaudeProvider`, and `OpenAIProvider` REST adapters.
  - `copilot_agent`: LangGraph `StateGraph` orchestrating retrieval, workspace egress opt-in checks, prompt-injection fencing, `LOCAL_GROUNDED` vs `EXTERNAL_LLM` execution, and citation verification.
- **Backend & Worker (`apps/api`, `apps/worker`):**
  - Migrations `0001_phase1` through `0008_phase8` implementing all 30 planned database entities.
  - Worker pipeline executes all 6 stages sequentially: `INGEST` -> `PARSE` -> `SECURITY` -> `API_DB` -> `EMBED` + recommendations -> `REPORT`.
- **Frontend (`apps/web`, `packages/shared`, `packages/ui`):** Next.js 15 App Router console covering landing, auth, workspaces (AI privacy, member removal, audit trail), projects (snapshot comparison), explorer, dependencies, code quality, security findings triage, technical debt register, React Flow architecture & ER diagrams, API docs/exports, interactive Repository Copilot Q&A, 4-tab Modernization Console, and 13-section Reports/Exports.
- **Evaluation & Production Readiness (Phase 9):** Empirical ground-truth benchmark corpus (`tests/benchmarks/`), `scripts/run_benchmarks.py`, recorded thesis evidence (`docs/research/PHASE9_EVALUATION_REPORT.md`), production deployment checklist (`docs/development/PRODUCTION_DEPLOYMENT.md`), and container build definitions (`infrastructure/docker/*`).

## Phase 10 Audit Notes & Verified Architectural Gaps (`docs/audit/PHASE10_CODEBASE_AUDIT.md`)

- **Vector Retrieval Execution Path:** `code_embeddings` uses `EmbeddingVector` (`pgvector` `Vector(1536)` on PostgreSQL, `JSON` on SQLite). Currently, `apps/api/src/codemind_api/services/ai_service.py` loads embedding rows into Python memory for similarity scoring rather than executing native PostgreSQL `pgvector` `<=>` cosine distance queries (`P2-3`, scheduled for Workstream `10.3`/`10.7`).
- **Worker Retry & Stage Boundaries:** `execute_ingestion_run` (`apps/worker/src/codemind_worker/ingestion_pipeline.py`) has been verified in SQLite inline mode; Celery retry cleanup idempotency and per-stage error attribution (`P0-3`), plus installing `semgrep` & `osv-scanner` inside `infrastructure/docker/worker.Dockerfile` (`P1-2`), are queued in Phase 10.
- **External Network & Auth Hardening:** `GitHubConnector` ref/redirect allowlisting (`P0-1`), `GeminiProvider` model URL validation & `429`/`5xx` retries (`P0-2`, `P1-5`), and sliding-window auth rate limiting (`P1-3`) are documented as open remediation targets prior to `v1.0.0-rc.1`.
