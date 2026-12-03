# CODEMIND AI — Living Architecture Summary

> Authoritative detailed specifications live in [`docs/architecture/SYSTEM_ARCHITECTURE.md`](./docs/architecture/SYSTEM_ARCHITECTURE.md), [`docs/architecture/DATABASE_DESIGN.md`](./docs/architecture/DATABASE_DESIGN.md), and [`docs/architecture/ADR.md`](./docs/architecture/ADR.md).

## Architectural Style

**Modular Monolith (`apps/api`) + Independent Background Workers (`apps/worker`) + Dedicated Frontend (`apps/web`)**, backed by **PostgreSQL (with `pgvector`)** and **Redis**.

## Implemented State (Through Phase 7)

- **Language Adapters (`packages/language-adapters`):** `PythonAdapter` (Python `ast` + Tree-sitter fallback) and `JsTsAdapter` (Tree-sitter JS/TS/TSX).
- **Analysis Core (`packages/analysis-core`):**
  - `ingestion.*`: Hardened ZIP extraction, file indexing, language/framework detection, GitHub REST connector.
  - `static_analysis.*`: Manifest dependency parsing, NetworkX internal import graph, measured complexity/LOC/duplication + heuristic maintainability, AST-backed architecture nodes/edges.
  - `security.*`: Controlled `SemgrepScannerAdapter` & `OsvScannerAdapter` subprocess wrappers, secret redaction, `CUSTOM_RULE` static checks, and `build_technical_debt_register`.
  - `intelligence.*`: Multi-framework API endpoint extraction (`extract_api_endpoints`, OpenAPI 3.1 & Markdown generators) and DB schema extraction (`extract_database_schema`, declared vs heuristic FK classification).
  - `recommendations.*`: Evidence-backed refactoring suggestions, symbol-accurate testing gap scaffolds, NetworkX reverse-dependency change-impact analysis, and 4-wave modernization roadmap builder.
- **AI Core (`packages/ai-core`):**
  - `embeddings`: AST/symbol-aligned source chunker with secret redaction, 1536-d normalized feature-hash embeddings, and hybrid cosine + lexical retrieval.
  - `providers`: Provider-independent `GeminiProvider`, `ClaudeProvider`, and `OpenAIProvider` REST adapters.
  - `copilot_agent`: LangGraph `StateGraph` orchestrating retrieval, workspace egress opt-in checks, prompt-injection fencing, `LOCAL_GROUNDED` vs `EXTERNAL_LLM` execution, and citation verification.
- **Backend & Worker (`apps/api`, `apps/worker`):**
  - Migrations `0001_phase1` through `0007_phase7` covering identity/RBAC/workspaces/projects, repositories/runs/files, architecture/dependencies/quality, security/technical debt, API/DB intelligence, AI Copilot/embeddings/provider configs, and Phase 7 recommendations.
  - Worker pipeline executes `INGEST` -> `PARSE` -> `SECURITY` -> `API_DB` -> `EMBED` + recommendation/roadmap persistence sequentially.
- **Frontend (`apps/web`, `packages/shared`, `packages/ui`):** Next.js 15 App Router console covering landing, auth, workspaces + AI privacy/key config, projects, explorer, dependencies, code quality, security findings triage, technical debt register, React Flow architecture & ER diagrams, API docs/exports, interactive Repository Copilot Q&A, and 4-tab Modernization Recommendations Console.
- **Pending Future Phases:** Assessment Reports & Team Collaboration (Phase 8) and Research Evaluation & Production Readiness (Phase 9).
