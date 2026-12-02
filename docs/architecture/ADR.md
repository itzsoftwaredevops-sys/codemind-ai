# Architecture Decision Records (ADR) — CODEMIND AI

## ADR-001: Modular Monolith + Celery Workers over Microservices

- **Status:** Accepted (Phase 0)
- **Context:** CODEMIND AI spans web APIs, authentication, multi-tenant persistence, static analysis, and AI orchestration. Early microservices introduce distributed transactions, network serialization overhead, and complex local dev setup.
- **Decision:** Implement the backend as a layered modular monolith in `apps/api` (FastAPI) paired with independent background workers in `apps/worker` (Celery + Redis).
- **Consequences:** Single relational transaction boundary in PostgreSQL, clean internal Python package boundaries (`packages/analysis-core`, `packages/language-adapters`, `packages/ai-core`), and straightforward future extraction if a workload requires independent scaling.

## ADR-002: Next.js App Router (TypeScript Strict) + FastAPI Backend Split

- **Status:** Accepted (Phase 0)
- **Context:** The platform requires interactive graph/ER visualizations (React Flow), rich developer UI (Tailwind + shadcn/ui), and heavy Python-native static/AI tooling (Python AST, Tree-sitter, NetworkX, LangGraph).
- **Decision:** Use Next.js App Router (`apps/web`) communicating with a versioned FastAPI REST API (`apps/api/v1`) via typed Zod schemas and TanStack Query.
- **Consequences:** Clear frontend/backend separation, OpenAPI-documented API contract, and native Python access for analysis and AI libraries.

## ADR-003: PostgreSQL + pgvector as Unified Relational & Vector Store

- **Status:** Accepted (Phase 0)
- **Context:** RAG retrieval must strictly obey workspace/project tenant isolation and correlate semantic chunks with structured `repository_files` and `analysis_runs`.
- **Decision:** Use PostgreSQL 16+ with the `pgvector` extension rather than adding a separate vector database service.
- **Consequences:** Tenant-scoped SQL joins in a single ACID database, fewer moving parts in Docker Compose, and simpler backup/migration management.

## ADR-004: Static-Only Untrusted Repository Processing

- **Status:** Accepted (Phase 0)
- **Context:** Analyzed repositories are untrusted user inputs and may contain malicious install scripts, `setup.py` payloads, or archive bombs.
- **Decision:** Never execute target repository code, package managers, or build scripts during static analysis. All parsing uses static ASTs (`ast`, Tree-sitter) and controlled subprocess invocations of trusted scanner binaries (`semgrep`, `osv-scanner`) with strict timeouts and resource caps.
- **Consequences:** Eliminates arbitrary code execution risk during analysis; dynamic execution (if ever added later) will require ephemeral isolated sandboxes.

## ADR-005: Container Python 3.12 Baseline vs. Host Python 3.14

- **Status:** Proposed / Pending Local Verification in Phase 1
- **Context:** The local development host runs Python `3.14.5`, while several ecosystem C-extension libraries (e.g., `tree-sitter`, `pydantic-core`, `psycopg`, `semgrep`) target Python `3.12` LTS for guaranteed wheel availability.
- **Decision:** Pin `python:3.12-slim` in `infrastructure/docker/*.Dockerfile` and CI matrix (3.12), while keeping Phase 0 pure-Python configs compatible with 3.12–3.14.
- **Consequences:** Prevents blocked builds in Docker/CI while allowing Phase 0 scripts to run immediately on the host. Phase 1 will verify native wheel support before locking `apps/api` dependencies on the host.

## ADR-006: Evidence-First Distinction (Fact vs. Heuristic vs. AI Inference)

- **Status:** Accepted (Phase 0)
- **Context:** Mixing speculative LLM output with deterministic AST/scanner facts undermines developer trust and academic validity.
- **Decision:** Every extracted architecture edge, quality metric, database relationship, impact estimate, and AI answer must carry explicit provenance (`evidence_source`, `metric_kind`, `is_declared`, `is_inferred`, file/line citations).
- **Consequences:** Enables rigorous precision/recall evaluation in Phase 9 and prevents misleading engineering recommendations.
