# AGENTS.md — Persistent AI Agent Operating Instructions

This file defines mandatory operating rules for every AI agent session working on **CODEMIND AI**.

## 1. Pre-Session Startup Checklist

Before writing any code in a new session, you MUST inspect:
1. `AGENTS.md` (this file)
2. `CODEMIND_ROADMAP.md` (current phase & incomplete tasks)
3. `CODEMIND_ARCHITECTURE.md` (active architecture & design decisions)
4. `CODEMIND_KNOWN_ISSUES.md` (environmental blockers, tool gaps, unresolved debt)
5. `CODEMIND_TEST_REPORT.md` (last verified test status)
6. `git status` and recent `git log`

Never assume prior session work is complete or bug-free without verifying the actual files and test results.

## 2. Core Engineering Prohibitions

- **NO Fake Data:** Never replace real static analysis, scanner execution, or database queries with hardcoded demonstration data in production flows.
- **NO Unverified Claims:** Never report tests, builds, linters, or Docker runs as passing unless executed after the final edit with observed output.
- **NO Untrusted Code Execution:** Never `exec`, `eval`, `import`, or run `npm install` / `python` inside analyzed target repositories during ordinary static analysis.
- **NO Secret Leakage:** Never commit `.env` files, tokens, passwords, or log sensitive source snippets.
- **NO Premature Microservices or Over-Engineering:** Keep the backend as a modular monolith (`apps/api`) with independent Celery workers (`apps/worker`) and clear adapter interfaces in `packages/`.
- **NO Scope Creep:** Implement only the currently authorized phase. Stop and ask for authorization before starting a new major phase unless explicitly pre-authorized.

## 3. Language & Dependency Discipline

- Introduce dependencies incrementally per phase (`Section 3` of master spec).
- Verify package compatibility on the active Python/Node runtime before adding to lockfiles or manifests.
- Initial supported analysis targets: **JavaScript, TypeScript, Python**. Do not claim support for other languages until their parser and test fixtures are implemented and passing.
- Distinguish clearly between:
  - **Measured facts** (AST nodes, declared imports, Semgrep/OSV findings, declared FK constraints)
  - **Heuristics / Estimates** (technical debt hours, inferred DB relationships, heuristic impact)
  - **AI Inferences** (LLM explanations, refactoring suggestions)

## 4. Required Living Documents

Keep these root documents synchronized after every phase or significant milestone:
- `CODEMIND_ROADMAP.md`
- `CODEMIND_CHANGELOG.md`
- `CODEMIND_ARCHITECTURE.md`
- `CODEMIND_TEST_REPORT.md`
- `CODEMIND_KNOWN_ISSUES.md`
- `CODEMIND_RESEARCH_LOG.md`

## 5. Monorepo Conventions

- Python packages use `src/` layout and `pyproject.toml`.
- Frontend/JS packages use `pnpm` workspaces (`apps/web`, `packages/shared`, `packages/ui`).
- Environment configuration is strictly loaded from environment variables documented in `.env.example`.
- All API routes are versioned under `/api/v1/` and follow the response envelope defined in `docs/api/API_SPECIFICATION.md`.
