# Testing Strategy — CODEMIND AI

## 1. Testing Pyramid & Layers

| Test Type | Location | Tools | Purpose |
| :--- | :--- | :--- | :--- |
| **Unit Tests** | `tests/unit/`, package `tests/` | `pytest`, Vitest/Jest (Phase 1+) | Pure logic, parsers, validators, language detectors, security redaction |
| **Integration Tests** | `tests/integration/` | `pytest`, FastAPI `TestClient`, PostgreSQL + Redis | Auth, RBAC, tenant isolation, Celery job execution, DB migrations |
| **Analysis Engine Tests** | `tests/fixtures/` | `pytest` against pinned JS/TS/Python fixtures | Deterministic AST extraction, dependency graphs, Semgrep/OSV normalization |
| **Security Tests** | `tests/unit/`, `tests/integration/` | `pytest` | Zip slip, archive bomb rejection, cross-tenant denial, secret redaction, prompt-injection boundaries |
| **Frontend & E2E Tests** | `apps/web/` | TypeScript `tsc --noEmit`, ESLint, Playwright (later phases) | UI rendering, API integration, graph interactions |
| **Research Benchmarks** | `tests/benchmarks/` | Custom evaluation harness (Phase 9) | Precision, Recall, F1, runtime performance |

## 2. Phase Gate Policy

A phase is NOT complete until:
1. All unit & integration tests for that phase pass without skipped/relaxed assertions.
2. Static type checking (`mypy` / `tsc --noEmit`) and linting (`ruff` / `eslint`) pass.
3. Target builds succeed (`next build` when web app exists).
4. Actual commands and observed results are recorded in `CODEMIND_TEST_REPORT.md`.

## 3. Honest Reporting Rule

If a tool or external dependency is unavailable in an environment (e.g., Docker not installed, external LLM API key absent), the exact scope and reason MUST be reported under "Not tested / Limitations" rather than claiming full verification.
