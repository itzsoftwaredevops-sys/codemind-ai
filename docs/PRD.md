# Product Requirements Document (PRD) — CODEMIND AI

**Product Name:** CODEMIND AI  
**Full Name:** AI-Powered Software Engineering Intelligence & Repository Modernization Platform  
**Tagline:** *"Understand. Analyze. Visualize. Secure. Modernize."*  
**Academic Classification:** B.Sc. Software Engineering Final Year Research & Commercial Product

---

## 1. Problem Statement

Software engineers, technical leads, and organizations inheriting legacy or unfamiliar codebases face steep onboarding curves, undocumented architectural coupling, hidden security vulnerabilities, outdated dependencies, and accumulating technical debt. Existing tools are fragmented: linters report isolated syntax issues, dependency scanners operate without architectural context, and generic AI chat assistants lack deterministic repository structure and hallucinate file paths or symbols.

CODEMIND AI unifies **deterministic static analysis**, **dependency & vulnerability intelligence**, **architectural/API/database extraction**, and **evidence-grounded AI reasoning** into one persistent, tenant-isolated engineering intelligence platform.

## 2. Target Personas

1. **Software Developer / Maintainer:** Needs rapid codebase onboarding, symbol/file citations, change-impact awareness, and refactoring guidance.
2. **Security & AppSec Engineer:** Needs normalized SAST (Semgrep) and SCA (OSV-Scanner) findings mapped to modules, endpoints, and verification status.
3. **Software Architect / Tech Lead:** Needs module dependency graphs, circular dependency detection, technical debt prioritization, and commit-over-commit trend comparison.
4. **Workspace Administrator:** Needs user/role governance, AI provider privacy controls, background job visibility, and audit trails.

## 3. Core Product Objectives (20 Capabilities)

1. Upload existing software repositories (ZIP archives).
2. Connect GitHub repositories (OAuth / GitHub App, branch & commit selection).
3. Inspect repository structure, file tree, and metadata.
4. Automatically detect programming languages and frameworks.
5. Extract software architecture and module relationships.
6. Generate interactive dependency graphs.
7. Analyze code quality and maintainability metrics.
8. Detect selected security vulnerabilities and insecure coding patterns.
9. Identify outdated and vulnerable dependencies.
10. Estimate and prioritize technical debt.
11. Discover API endpoints and generate documentation.
12. Extract supported database schemas and relationships.
13. Answer repository-wide natural language questions.
14. Provide code explanations grounded in file and line references.
15. Generate evidence-backed refactoring recommendations.
16. Identify testing gaps and suggest test scaffolds.
17. Perform static/heuristic change-impact analysis.
18. Generate comprehensive engineering reports (Web, Markdown, PDF).
19. Compare repository analysis across commits.
20. Develop modernization roadmaps for legacy systems.

## 4. Functional Modules (Modules 1–18)

- **Module 1: Identity & Access Management** — Registration, login/logout, email verification, password reset, secure sessions, RBAC (`SUPER_ADMIN`, `WORKSPACE_OWNER`, `ADMIN`, `DEVELOPER`, `VIEWER`).
- **Module 2: Workspace & Project Management** — Multi-tenant workspaces, project lifecycle (create, rename, archive, delete, history, member invitations).
- **Module 3: Repository Ingestion** — Safe ZIP upload & extraction (size, path traversal, archive bomb checks) and GitHub connector.
- **Module 4: Repository Explorer** — Directory tree, language/size stats, commit metadata, source inspection.
- **Module 5: Architecture Intelligence** — Discovery of modules, services, controllers, models, routes, entry points; interactive React Flow visualization.
- **Module 6: Dependency Intelligence** — Manifest/lockfile parsing, direct/transitive deps, internal coupling, circular dependency detection.
- **Module 7: Code Quality Intelligence** — Cyclomatic complexity, function length, duplication, maintainability indicators, code smells (measured vs. heuristic separated).
- **Module 8: Security Intelligence** — Semgrep + OSV-Scanner integration, normalized severity (`CRITICAL`–`INFORMATIONAL`), confidence, evidence, false-positive dismissal.
- **Module 9: Technical Debt Intelligence** — Debt register, priority ranking, risk indicators, effort *ranges* (explicitly marked as estimates).
- **Module 10: API Intelligence** — HTTP methods, routes, handlers, request/response models, auth indicators, OpenAPI/Markdown export.
- **Module 11: Database Intelligence** — Schema extraction (Prisma, SQLAlchemy, SQL DDL), ER diagrams, declared vs. inferred relationships.
- **Module 12: AI Repository Copilot** — RAG + LangGraph agent grounded in retrieved code & analysis facts, citing file paths & line ranges, honoring provider privacy settings.
- **Module 13: Refactoring Intelligence** — Evidence-backed recommendations with rationale, risks, and optional non-destructive patch proposals in later phases.
- **Module 14: Testing Intelligence** — Untested modules, high-complexity targets, test case suggestions (no fabricated coverage claims).
- **Module 15: Change Impact Intelligence** — Direct/indirect dependents, affected endpoints/entities/tests, explicitly labeled static/heuristic estimate.
- **Module 16: Engineering Reports** — 13-section assessment report with Web, Markdown, and PDF exports.
- **Module 17: Project History** — Analysis snapshots, commit diffs, resolved vs. new findings, quality trends.
- **Module 18: Administration** — User/workspace/role management, job monitoring, AI provider configuration, system health, audit logs.

## 5. Language & Framework Support Matrix (Initial Scope)

| Language | Initial Status | Adapters / Tooling | Frameworks Detected |
| :--- | :--- | :--- | :--- |
| Python | Fully Supported (Phase 2–4) | `ast`, Tree-sitter, Semgrep, OSV-Scanner | Django, Flask, FastAPI |
| TypeScript | Fully Supported (Phase 2–4) | Tree-sitter, Semgrep, OSV-Scanner | Next.js, React, NestJS, Express, Vue, Angular |
| JavaScript | Fully Supported (Phase 2–4) | Tree-sitter, Semgrep, OSV-Scanner | React, Express, Vue, Next.js |
| Java, Go, PHP, C, C++, C#, Rust, Solidity, Kotlin | Extensible Adapter Stubs (`Detected Only`) | Language detector only until adapters built | Manifest detection only |

## 6. Non-Functional Requirements

- **Security:** Untrusted repositories are never executed; strict tenant isolation enforced on backend queries; secrets never logged or committed.
- **Reliability:** Idempotent Celery analysis tasks with retry policies, explicit failure states, and graceful degradation when optional external AI providers are unavailable.
- **Transparency:** Measured facts, heuristic scores, and AI inferences are visually and structurally distinguished across APIs and UI.
- **Performance & Scalability:** Modular monolith with async workers; incremental chunked RAG retrieval (never dumping full repositories to LLMs).
- **Accessibility & UX:** Dark-first developer UI (`#0B1120` / slate surfaces, electric blue primary, restrained status accents), responsive layouts, explicit loading/empty/error/forbidden states.
