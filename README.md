# CODEMIND AI

**AI-Powered Software Engineering Intelligence & Repository Modernization Platform**

> *"Understand. Analyze. Visualize. Secure. Modernize."*

CODEMIND AI is a full-stack software engineering intelligence platform and B.Sc. Software Engineering Final Year Research Project. It enables developers and engineering teams to ingest existing software repositories, perform deterministic static and structural analysis, detect security and dependency risks, visualize software architecture and database schemas, and query an evidence-grounded AI repository copilot.

## Current Project Status

- **Current Phase:** Phase 0 — Project Discovery and Foundation (Complete pending Phase 1 authorization)
- **Next Phase:** Phase 1 — Frontend, Authentication, and Workspace Management

See [`CODEMIND_ROADMAP.md`](./CODEMIND_ROADMAP.md) for detailed phase tracking.

## Monorepo Structure

```text
codemind-ai/
├── apps/
│   ├── web/                 # Next.js (App Router, TypeScript, Tailwind, shadcn/ui)
│   ├── api/                 # FastAPI REST API, Auth, Orchestration, OpenAPI
│   └── worker/              # Celery asynchronous analysis and embedding workers
├── packages/
│   ├── shared/              # Shared TypeScript contracts, schemas, constants
│   ├── ui/                  # Shared UI design system and components
│   ├── analysis-core/       # Deterministic analysis orchestration & metrics
│   ├── language-adapters/   # Tree-sitter / AST adapters (JS, TS, Python, extensible)
│   └── ai-core/             # Provider-independent LLM, RAG, and LangGraph orchestration
├── infrastructure/
│   └── docker/              # Dockerfiles and database initialization scripts
├── docs/
│   ├── PRD.md               # Product Requirements Document
│   ├── architecture/        # System Architecture, Database Design, ADRs
│   ├── api/                 # REST API Specification
│   ├── security/            # Security & Threat Model
│   ├── development/         # Roadmap, Testing Strategy, Development Guide
│   └── research/            # Academic Research Methodology & Evidence Folder
├── scripts/                 # Environment verification and developer scripts
├── tests/                   # Unit, integration, fixtures, and benchmark suites
├── docker-compose.yml       # Local PostgreSQL (pgvector), Redis, API, Worker, Web
├── .env.example             # Environment variable contract (no secrets)
└── AGENTS.md                # Persistent operating instructions for AI agents
```

## Documentation Index

| Document | Purpose |
| :--- | :--- |
| [Product Requirements (`docs/PRD.md`)](./docs/PRD.md) | Vision, personas, 18 functional modules, NFRs |
| [System Architecture (`docs/architecture/SYSTEM_ARCHITECTURE.md`)](./docs/architecture/SYSTEM_ARCHITECTURE.md) | Layered modular monolith + worker architecture |
| [Database Design (`docs/architecture/DATABASE_DESIGN.md`)](./docs/architecture/DATABASE_DESIGN.md) | Normalized 30-entity PostgreSQL + pgvector schema |
| [Architecture Decisions (`docs/architecture/ADR.md`)](./docs/architecture/ADR.md) | Key architectural decision records |
| [Security Model (`docs/security/SECURITY_MODEL.md`)](./docs/security/SECURITY_MODEL.md) | Untrusted repo isolation, auth, privacy, RBAC |
| [API Specification (`docs/api/API_SPECIFICATION.md`)](./docs/api/API_SPECIFICATION.md) | Versioned REST API contract & response envelopes |
| [Testing Strategy (`docs/development/TESTING_STRATEGY.md`)](./docs/development/TESTING_STRATEGY.md) | Unit, integration, security, and benchmark testing |
| [Development Guide (`docs/development/DEVELOPMENT_GUIDE.md`)](./docs/development/DEVELOPMENT_GUIDE.md) | Local setup, tooling, and verification commands |
| [Implementation Roadmap (`docs/development/IMPLEMENTATION_ROADMAP.md`)](./docs/development/IMPLEMENTATION_ROADMAP.md) | Detailed breakdown of Phases 0–9 |
| [Research Methodology (`docs/research/RESEARCH_METHODOLOGY.md`)](./docs/research/RESEARCH_METHODOLOGY.md) | B.Sc. research questions, evaluation metrics, artifacts |

## Engineering Principles

1. **Deterministic Evidence First:** Architecture graphs, dependencies, API endpoints, schemas, and security findings must derive from real parsed source code and real scanner outputs—never fabricated data.
2. **Untrusted Repository Isolation:** Uploaded or cloned repositories are treated as untrusted input and are never executed during ordinary static analysis.
3. **Clear Separation of Facts vs. Inference:** Measured static metrics and declared relationships are strictly distinguished from AI-inferred or heuristic outputs.
4. **Phased Delivery:** Each phase passes explicit verification gates before proceeding to the next.

## Quick Verification (Phase 0)

```powershell
python scripts/verify_env.py
python -m pytest tests/unit
```

See [`docs/development/DEVELOPMENT_GUIDE.md`](./docs/development/DEVELOPMENT_GUIDE.md) for full setup instructions.
