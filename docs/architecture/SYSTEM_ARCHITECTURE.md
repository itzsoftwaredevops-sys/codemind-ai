# System Architecture — CODEMIND AI

## 1. Architectural Pattern

CODEMIND AI is designed as a **Modular Monolith (`apps/api`) supported by Independent Asynchronous Workers (`apps/worker`) and a Dedicated Frontend (`apps/web`)**. Microservices are intentionally avoided in early development to preserve transactional consistency, rapid iteration, and low operational overhead while maintaining strict internal module boundaries.

```mermaid
flowchart LR
    User["Developer / Architect / Admin"] --> Web["apps/web (Next.js App Router)"]
    Web -->|HTTPS REST + Cookies/JWT| API["apps/api (FastAPI Modular Monolith)"]
    API -->|SQL / pgvector| PG[("PostgreSQL + pgvector")]
    API -->|Enqueue Jobs / Cache| Redis[("Redis")]
    API -->|Artifact Read/Write| Storage["Repository Snapshot Storage"]
    Redis -->|Celery Tasks| Worker["apps/worker (Celery Workers)"]
    Worker --> Analysis["packages/analysis-core & language-adapters"]
    Worker --> AI["packages/ai-core (LLM / RAG / LangGraph)"]
    Worker -->|Persist Results| PG
    Worker -->|Read Untrusted Source| Storage
    AI -->|Authorized Requests Only| LLM["External LLM Providers (Gemini / Claude / OpenAI)"]
```

## 2. Logical Layers & Monorepo Mapping

| Logical Layer | Responsibility | Monorepo Location |
| :--- | :--- | :--- |
| **A. Presentation Layer** | Marketing site, Auth UI, Dashboards, Explorer, React Flow diagrams, Copilot, Reports | `apps/web`, `packages/ui`, `packages/shared` |
| **B. Application / API Layer** | Auth, Users, Workspaces, Projects, Repositories, Analysis Orchestration, Reports, Admin | `apps/api` |
| **C. Repository Ingestion Layer** | Safe ZIP extraction, GitHub connector, normalization, indexing, language/framework detection | `apps/worker` + `packages/analysis-core` |
| **D. Static Analysis Layer** | Tree-sitter & Python AST parsing, NetworkX graphs, metrics, Semgrep, OSV-Scanner, API & DB extractors | `packages/analysis-core`, `packages/language-adapters` |
| **E. Intelligence Layer** | Chunking, embeddings, semantic retrieval, LangGraph copilot, impact/refactoring/report engines | `packages/ai-core` |
| **F. Persistence Layer** | Normalized relational entities, vector embeddings, object/snapshot storage | PostgreSQL + `pgvector`, local/object storage |
| **G. Worker Layer** | Async job execution, retries, progress reporting, isolated subprocess scanners | `apps/worker` (Celery + Redis) |

## 3. Adapter & Interface Boundaries

To ensure tools can be swapped without redesigning the platform:
- `LanguageAdapter` protocol (`packages/language-adapters`): normalizes AST symbols, imports, functions, classes, and routes per language.
- `SecurityScannerAdapter` protocol (`packages/analysis-core`): wraps Semgrep and OSV-Scanner behind controlled subprocess wrappers with timeout, memory limits, and normalized finding schemas.
- `LLMProviderAdapter` protocol (`packages/ai-core`): abstracts Gemini, Claude, and OpenAI behind a unified request/response, token-tracking, and redaction pipeline.

## 4. Data Flow During Repository Analysis

1. **Ingestion:** User uploads a ZIP or selects a GitHub repo/branch/commit via `apps/web` -> `apps/api` validates permissions and stores the raw artifact safely -> creates `analysis_runs` & `analysis_jobs` records -> dispatches Celery task.
2. **Normalization & Indexing:** `apps/worker` extracts/clones into an isolated per-job temporary directory (traversal & size checks enforced), builds `repository_files` index, detects manifests, languages, and frameworks.
3. **Deterministic Analysis:** `language-adapters` parse supported files (Python, JS, TS); `analysis-core` constructs `architecture_nodes`, `architecture_edges`, `dependencies`, `quality_metrics`, `api_endpoints`, `database_entities`, and `database_relationships`.
4. **Security & Debt:** Controlled subprocesses execute Semgrep and OSV-Scanner; findings normalize into `security_findings` and feed `technical_debt_items`.
5. **Semantic Indexing (Optional / Authorized):** Only if workspace AI policy permits, sanitized source chunks are embedded into `code_embeddings` (`pgvector`).
6. **Consumption:** `apps/web` queries REST endpoints for interactive exploration, visualizations, and AI copilot Q&A.
