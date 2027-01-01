# CODEMIND AI

**AI-Powered Software Engineering Intelligence & Repository Modernization Platform**

> *"Understand. Analyze. Visualize. Secure. Modernize."*

CODEMIND AI is a full-stack software engineering intelligence platform and B.Sc. Software Engineering Final Year Research Project. It enables engineering teams to ingest existing software repositories (JavaScript, TypeScript, and Python), execute deterministic static and security analysis without running untrusted repository code, visualize module architectures and database schemas, query an evidence-grounded AI repository copilot, simulate change impact, and export multi-format engineering assessment reports.

---

## Current Project Status

* **Completed Phases:** **Phases 0–10 (`v1.0.0-rc.1` Release Candidate)** implemented and verified across local QA + Linux Container CI.
* **Local Verification Baseline:** `scripts/dev-check.ps1` (`verify_env.py`, `ruff`, strict `mypy` across `106` Python files, `pytest`, `tsc`, `next lint`, `next build`), `pnpm exec playwright test` (`3` real-browser E2E workflows covering Auth, Ingestion/Analysis/Copilot/Reports/PDF/MD Downloads, and Cross-Tenant Isolation), and `scripts/run_scale_benchmarks.py` (`100` / `1,000` / `5,000`-file corpora) verified locally.
* **Linux Container & Live DB Verified (CI Run [`47128551348`](https://github.com/itzsoftwaredevops-sys/codemind-ai/actions/runs/47128551348)):** Live `PostgreSQL 16 + pgvector`, `Redis 7 + Celery` worker execution, and hardened Docker worker scans using real `Semgrep` (`1.188.0`) & `OSV-Scanner` (`2.7.1`) passed against controlled positive and clean negative control repositories.
* **Reports & Audit Documentation:**
  * Independent Codebase Audit: [`docs/audit/PHASE10_CODEBASE_AUDIT.md`](./docs/audit/PHASE10_CODEBASE_AUDIT.md)
  * Security Assessment: [`docs/audit/PHASE10_SECURITY_ASSESSMENT.md`](./docs/audit/PHASE10_SECURITY_ASSESSMENT.md)
  * Scale & Concurrency Results: [`docs/research/evidence/PHASE10_PERFORMANCE_RESULTS.md`](./docs/research/evidence/PHASE10_PERFORMANCE_RESULTS.md)

See [`CODEMIND_ROADMAP.md`](./CODEMIND_ROADMAP.md) and [`docs/audit/PHASE10_CODEBASE_AUDIT.md`](./docs/audit/PHASE10_CODEBASE_AUDIT.md) for full status tracking.

---

[Project overview · CODEMIND AI and repository analysis](https://abdulganiyyu-dev.web.app/projects/codemind-ai)

## Feature Overview

* **Identity, RBAC & Multi-Tenant Workspaces (Phase 1):** Argon2id password hashing, HS256 JWT access tokens, HttpOnly refresh session rotation, double-submit `X-CSRF-Token` validation, workspace roles (`WORKSPACE_OWNER`, `ADMIN`, `DEVELOPER`, `VIEWER`, `SUPER_ADMIN`), and project/audit management.
* **Hardened Repository Ingestion (Phase 2):** Streaming size-capped ZIP upload/extraction with Zip Slip, symlink, and compression-ratio bomb checks; read-only GitHub REST v3 connector; content hashing; framework detection (FastAPI, Flask, Django, Express, NestJS, Next.js, React, Vue, Angular); and normalized file indexing.
* **Deterministic Static Analysis Engine (Phase 3):** Python `ast` (with `tree-sitter-python` fallback) and Tree-sitter JS/TS/TSX adapters extracting symbols, imports, cyclomatic complexity, nesting depth, LOC/SLOC, NetworkX dependency graphs, import cycles, fan-in/fan-out instability coupling, and 6-line normalized duplicate blocks.
* **Security Scanning & Technical Debt Register (Phase 4):** Native `CUSTOM_RULE` AST/pattern security checks, secret redaction before persistence, controlled `shell=False` adapters for `Semgrep` and `OSV-Scanner` with explicit `TOOL_UNAVAILABLE`/`ERROR` coverage reporting, triage workflows, and deterministic `is_estimate=True` technical debt prioritization.
* **Architecture, API & Database Intelligence (Phase 5):** Interactive `@xyflow/react` Architecture and Database ER diagrams; route extraction across FastAPI, Flask, Django, Express, NestJS, and Next.js App Router with OpenAPI 3.1.0 JSON & Markdown export; and SQLAlchemy, Prisma, and SQL DDL extraction clearly separating **declared foreign keys** (`is_declared=true`) from **heuristic inferences** (`is_declared=false`).
* **AI Repository Copilot & Privacy Controls (Phase 6):** AST/symbol-aware repository code chunking, 1536-d feature-hash embeddings, Fernet-encrypted workspace API key storage (`APP_ENCRYPTION_KEY`), workspace-level `allow_code_egress` opt-in guard (default `false`), prompt-injection context fencing, LangGraph `StateGraph` retrieval workflow with `LOCAL_EXTRACTIVE` no-egress mode and external REST adapters (`GeminiProvider`, `ClaudeProvider`, `OpenAIProvider`), and citation validation stripping ungrounded paths.
* **Engineering Recommendations & Change-Impact Simulation (Phase 7):** Evidence-backed refactoring suggestions, framework-appropriate starter test scaffolds (`pytest` / `vitest`), NetworkX reverse-dependency blast-radius impact simulator, and 4-wave modernization roadmap generation.
* **13-Section Reports & Snapshot Diffing (Phase 8):** Multi-section Web JSON, Markdown (`.md`), and binary multi-page PDF (`fpdf2`) assessment reports, cross-run snapshot comparisons, workspace member removal, and workspace/admin audit trails.
* **Empirical Evaluation & Benchmarks (Phase 9):** Labeled ground-truth benchmark corpus under `tests/benchmarks/` evaluated via `scripts/run_benchmarks.py`.

---

## Technology Stack

| Layer | Technologies Verified in Repository Manifests |
| :--- | :--- |
| **Frontend** | Next.js `15.2.4` (App Router), React `19`, TypeScript `5.7`, Tailwind CSS `3.4`, TanStack Query `5`, `@xyflow/react` (`12.12`), Lucide icons, Zod |
| **Backend API** | FastAPI, Uvicorn, SQLAlchemy `2.x`, Alembic, Pydantic `v2`, `pydantic-settings`, `psycopg[binary]`, Argon2 (`argon2-cffi`), PyJWT, `cryptography` (Fernet) |
| **Background Jobs** | Celery `5.x`, Redis `5+` (with `JOB_DISPATCH_MODE=inline` fallback for single-process local development) |
| **Database & Vectors** | PostgreSQL `16` + `pgvector` (`0.3+`) in production/Docker; SQLite JSON fallback in local/test harnesses |
| **Static Analysis & Reports** | `tree-sitter`, `tree-sitter-python`, `tree-sitter-javascript`, `tree-sitter-typescript`, `networkx`, `fpdf2`, `httpx` |
| **AI Orchestration** | `langgraph`, `packages/ai-core` REST adapters (`Gemini`, `Claude`, `OpenAI`) + deterministic `LOCAL_EXTRACTIVE` |
| **QA & Tooling** | `pytest`, `ruff`, `mypy`, `eslint`, `tsc`, `pnpm` workspaces |

---

## Architecture Overview & Monorepo Structure

CODEMIND AI uses a **Modular Monolith (`apps/api`) + Independent Background Worker (`apps/worker`) + Dedicated Frontend (`apps/web`)** backed by PostgreSQL (`pgvector`) and Redis. All static/AI packages live in isolated domain packages under `packages/`, and background ingestion runs through 6 sequential stages: `INGEST` -> `PARSE` -> `SECURITY` -> `API_DB` -> `EMBED` (+ recommendations) -> `REPORT`.

```text
codemind-ai/
├── apps/
│   ├── web/                 # Next.js 15 App Router UI (36 compiled routes)
│   ├── api/                 # FastAPI REST API (/api/v1/*), Auth, RBAC, Alembic (0001..0008)
│   └── worker/              # Celery worker tasks & 6-stage repository analysis pipeline
├── packages/
│   ├── shared/              # Shared TypeScript contracts, schemas, RBAC helpers
│   ├── ui/                  # Shared dark-first UI component library
│   ├── analysis-core/       # Ingestion, static graphs, security, intelligence, recs, reporting
│   ├── language-adapters/   # Python AST & Tree-sitter JS/TS/TSX adapters
│   └── ai-core/             # Chunking, embeddings, LLM REST adapters & LangGraph Copilot
├── infrastructure/
│   └── docker/              # Postgres init SQL & API / Worker / Web Dockerfiles
├── docs/
│   ├── PRD.md               # Product Requirements Document
│   ├── architecture/        # System Architecture, 30-entity Database Design, ADRs
│   ├── api/                 # Versioned REST API Specification
│   ├── security/            # Threat Model & Untrusted Code Isolation Rules
│   ├── development/         # Roadmap, Testing Strategy, Dev Guide, Production Deployment
│   ├── audit/               # Phase 10 Independent Codebase Audit (Workstream 10.1)
│   └── research/            # Academic Research Methodology, Evaluation & Evidence
├── scripts/                 # Env verification, dev-check, benchmark evaluation scripts
├── tests/                   # Unit, integration, fixture & labeled benchmark suites
├── docker-compose.yml       # PostgreSQL (pgvector:pg16), Redis 7, API, Worker, Web
├── .env.example             # Environment configuration contract (no secrets)
└── AGENTS.md                # Persistent operating rules for AI engineering sessions
```

---

## Screenshots

* **Frontend Architecture:** Updated UI fixes (sidebar scrolling, binary download `401` refresh retry) and full Playwright E2E suite verified (`3 passed` across Workflows A–G against live `uvicorn` + Next.js).

---

## Installation Instructions

### Prerequisites

* **Python:** `3.12+` (Docker images pin `python:3.12-slim`; local tests verified on Python `3.14.5` and CI Python `3.12`)
* **Node.js:** `20+` or `22+` / `24+` with **pnpm** `10+` (`12.31.0` configured in `package.json`)
* **Docker & Docker Compose** (for PostgreSQL + `pgvector`, Redis, and Celery worker stack)

### 1. Python Workspace Packages (Local Virtual Environment)

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/macOS:        source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install -e ./packages/language-adapters -e ./packages/analysis-core -e ./packages/ai-core -e ./apps/worker -e ./apps/api pytest ruff mypy
```

### 2. Frontend Workspace Packages

```bash
pnpm install --frozen-lockfile
```

---

## Local Development Instructions

### Option A — Containerized Full Stack (PostgreSQL + pgvector + Redis + Celery + API + Web)

1. Copy `.env.example` to `.env` and set strong values for `JWT_SECRET_KEY`, `APP_ENCRYPTION_KEY`, and `POSTGRES_PASSWORD`.
2. Build and start the Compose stack:
   ```bash
   docker compose up -d --build
   ```
3. Verify API health at `http://localhost:8000/api/v1/health` and open the web console at `http://localhost:3000`.

### Option B — Local API + Frontend (SQLite + Inline Background Tasks)

Useful when Docker/Redis is unavailable on a developer workstation:

1. From `apps/api`, apply migrations (`0001_phase1` -> `0008_phase8`) to a local SQLite or PostgreSQL database and launch FastAPI:
   ```powershell
   $env:DATABASE_URL="sqlite:///./codemind_local.db"
   $env:JOB_DISPATCH_MODE="inline"
   Push-Location apps/api
   ..\..\.venv\Scripts\python.exe -m alembic upgrade head
   ..\..\.venv\Scripts\python.exe -m uvicorn codemind_api.main:app --reload --port 8000
   Pop-Location
   ```
2. Launch Next.js in a second terminal:
   ```powershell
   pnpm run dev:web
   ```

---

## Environment Configuration

Copy `.env.example` to `.env` for local runs (`.env` is gitignored and verified absent by CI/scripts). Key variables include:

| Variable | Purpose | Default / Contract |
| :--- | :--- | :--- |
| `APP_ENV` | Runtime mode (`development`, `test`, `production`) | `development` |
| `DATABASE_URL` | SQLAlchemy connection string | PostgreSQL + `psycopg` in Compose; SQLite fallback supported for dev/tests |
| `JWT_SECRET_KEY` | HS256 signing key (`>= 32` random bytes required outside dev) | Placeholder in `.env.example` |
| `APP_ENCRYPTION_KEY` | Fernet encryption key for workspace AI keys | Placeholder in `.env.example` |
| `COOKIE_SECURE` | Secure flag on auth/refresh cookies | `false` locally; **`true` in production** |
| `DEV_EXPOSE_AUTH_TOKENS` | Dev preview token return when SMTP is unconfigured | `false` (strictly blocked in `production`) |
| `JOB_DISPATCH_MODE` | `auto`, `celery`, or `inline` | `auto` (falls back to inline if Redis unreachable) |
| `STORAGE_BACKEND` | `local` filesystem or `gcs` (Google Cloud Storage) | `local` (`gcs` + `GCS_BUCKET_NAME` for Cloud Run) |
| `STORAGE_ROOT` | Extracted snapshots & scratch workspace | `./storage` |
| `INVITE_ONLY_REGISTRATION` | Gate registration to `BETA_INVITE_CODES` / `BETA_ALLOWED_EMAILS` | `false` (`true` for Private Beta) |
| `APP_LOG_FORMAT` | API/worker log format (`text` or `json` Cloud Logging) | `text` (`json` on Cloud Run) |
| `AI_ALLOW_EXTERNAL_EGRESS_DEFAULT` | Default workspace setting for external LLM code egress | `false` |
| `MAX_UPLOAD_SIZE_MB` / `MAX_EXTRACTED_SIZE_MB` / `MAX_ARCHIVE_FILES` | Upload and archive bomb protection bounds | `100` MB / `500` MB / `25000` files |

---

## Testing Instructions

Run the complete local verification suite:

```powershell
# Windows
powershell -ExecutionPolicy Bypass -File scripts/dev-check.ps1

# Linux / macOS
bash scripts/dev-check.sh
```

Or run individual checks directly:

```bash
python scripts/verify_env.py
ruff check .
mypy apps/api/src apps/worker/src packages/analysis-core/src packages/language-adapters/src packages/ai-core/src
pytest tests -v
pnpm run typecheck:web
pnpm run lint:web
pnpm run build:web
python scripts/run_benchmarks.py --write-evidence
```

Latest verified test results and explicit untested areas are recorded in [`CODEMIND_TEST_REPORT.md`](./CODEMIND_TEST_REPORT.md).

---

## Deployment Instructions

Production deployment topology, TLS/cookie/secret hardening checks, and container instructions are documented in [`docs/development/PRODUCTION_DEPLOYMENT.md`](./docs/development/PRODUCTION_DEPLOYMENT.md).

Validate Compose syntax before building:

```bash
docker compose -f docker-compose.yml config --quiet
docker compose up -d --build
```

> **Release Candidate & Phase 11 Deployment Readiness Note:** Phase 10 security hardening (`P0`–`P1` fixes), Playwright E2E, scale benchmarks, and Linux CI PostgreSQL/`pgvector`/Celery + Docker `Semgrep`/`OSV-Scanner` checks have passed (`v1.0.0-rc.1`). Phase 11 Stage 11A–11B cloud configuration is complete (`firebase.json`, `apphosting.yaml`, pluggable GCS backend, `/api/v1/ready`, JSON logging, Private Beta invite gate, and manual WIF CI/CD templates); live GCP/Firebase provisioning (`Stage 11C`) is documented under [`docs/deployment/`](./docs/deployment/GOOGLE_CLOUD_DEPLOYMENT_GUIDE.md) and awaits owner approval.

---

## Security & Privacy Statement

1. **Untrusted Repository Isolation:** Analyzed repositories are treated strictly as untrusted data. CODEMIND AI never executes `eval`, `exec`, target-repo scripts, or package installations inside uploaded/cloned code during static analysis.
2. **Evidence vs. Estimates & AI Inferences:** Measured AST metrics and declared foreign keys (`is_declared=true`) are stored and labeled separately from heuristic estimates (`is_estimate=true`) and LLM outputs.
3. **AI Code Egress Opt-In & Secret Redaction:** External AI calls (`Gemini`, `Claude`, `OpenAI`) are disabled by default (`allow_code_egress=false`). Sensitive patterns are masked via `redact_sensitive_snippet`, context snippets are isolated inside prompt fences, workspace API keys are encrypted at rest with Fernet, and external LLM citations are verified against indexed repository paths.
4. **Phase 10 Security Hardening Status:** Critical/high audit findings (`GitHubConnector` ref/redirect SSRF guards, LLM model allowlisting & `429`/`5xx` retries, auth brute-force rate limiting, idempotent Celery retries, `postcss` dependency override) have been remediated and verified in [`docs/audit/PHASE10_SECURITY_ASSESSMENT.md`](./docs/audit/PHASE10_SECURITY_ASSESSMENT.md).

---

## Research Contribution

CODEMIND AI serves as an empirical software engineering intelligence platform investigating four research questions (`RQ1`–`RQ4`) detailed in [`docs/research/RESEARCH_METHODOLOGY.md`](./docs/research/RESEARCH_METHODOLOGY.md):

* **Phase 9 Evaluation Snapshot (`docs/research/PHASE9_EVALUATION_REPORT.md`):** On 3 small labeled ground-truth repositories (`py_fastapi_service`, `ts_express_prisma`, `js_mixed_controls`), deterministic extraction achieved `F1 = 1.0000` on labeled architecture edges (`6/6`), API routes (`4/4`), DB relationships (`3/3`), and `CUSTOM_RULE` findings (`3/3` with negative controls); Copilot citation validation achieved `14/14` valid citations and `3/3` hallucinated path rejections (`httpx.MockTransport` + `LOCAL_EXTRACTIVE`).
* **Phase 10 Scale & Scanner Verification (`docs/research/evidence/PHASE10_PERFORMANCE_RESULTS.md`, `docs/audit/SECURITY_SCANNER_VERIFICATION.md`):** Measured synthetic repositories at Small (`102` files, `1,402.6 ms`, `6.32 MB`), Medium (`1,002` files, `14,744.58 ms`, `53.89 MB`), and Large (`5,002` files, `85,633.56 ms`, `83.08 MB`) plus `4` concurrent jobs (`4,284.74 ms`); verified live `Semgrep 1.188.0`, `OSV-Scanner 2.7.1`, and `PostgreSQL 16 + pgvector` execution in CI Run `47128551348`.

---

## Known Limitations

Key tracked limitations from [`CODEMIND_KNOWN_ISSUES.md`](./CODEMIND_KNOWN_ISSUES.md) and [`docs/audit/PHASE10_CODEBASE_AUDIT.md`](./docs/audit/PHASE10_CODEBASE_AUDIT.md):

* **`KI-001` (Live PostgreSQL / Redis / Celery Local Absence):** PostgreSQL, Redis, and Docker Desktop are absent on the local Windows workstation; automated live container verification is executed via [`.github/workflows/ci-infra-and-scanners.yml`](./.github/workflows/ci-infra-and-scanners.yml).
* **`KI-003` (No Outbound SMTP):** Email verification and password recovery rely on stored SHA-256 `auth_tokens` (with guarded dev preview only when `APP_ENV!=production` and `DEV_EXPOSE_AUTH_TOKENS=true`).
* **`KI-005` (External Security Binaries on Windows):** `semgrep` and `osv-scanner` (`v2.7.1`) are installed inside `infrastructure/docker/worker.Dockerfile` and verified in Linux container CI; native Windows dev falls back transparently to `TOOL_UNAVAILABLE` alongside `CUSTOM_RULE`.
* **Language Support Scope:** Full static AST/CST & intelligence extraction currently covers **JavaScript, TypeScript, and Python**.
* **`KI-007` (JS Production Advisories Cleared; Dev-Only Tooling Residuals):** Both `zod < 4.6.6` (`GHSA-mrhx-c7xc-m3w5`) and repository-pinned `pnpm` (`GHSA-jg5c-8mvg-5wph` / `CVE-2026-145650`, now pinned to `pnpm@12.31.0`) are cleared (`pnpm audit --prod`: `0/0/0/0/0`). Full `pnpm audit` retains `7` dev-only ESLint transitive advisories (`minimatch`, `@isaacs/nonrecursive-glob-match`, `js-yaml`). Isolated `pip-audit` identified `5` distinct transitive Python advisories with no published upstream fix (`orjson==3.13.0`, `pillow==13.0.0`; `KI-013`).

---

## Contribution Guidelines

See [`CONTRIBUTING.md`](./CONTRIBUTING.md) and [`AGENTS.md`](./AGENTS.md) for phased workflow rules, branch/commit conventions, strict code quality standards, untrusted-code safety requirements, and mandatory living document updates.

---

## License

Released under the **MIT License**. See [`LICENSE`](./LICENSE).

---

## Documentation Index

| Document | Purpose |
| :--- | :--- |
| [Phase 10 Codebase Audit (`docs/audit/PHASE10_CODEBASE_AUDIT.md`)](./docs/audit/PHASE10_CODEBASE_AUDIT.md) | Independent verification status & prioritized `P0`–`P3` findings |
| [Product Requirements (`docs/PRD.md`)](./docs/PRD.md) | Vision, personas, 18 functional modules, non-functional requirements |
| [System Architecture (`docs/architecture/SYSTEM_ARCHITECTURE.md`)](./docs/architecture/SYSTEM_ARCHITECTURE.md) | Modular monolith + Celery worker architecture |
| [Database Design (`docs/architecture/DATABASE_DESIGN.md`)](./docs/architecture/DATABASE_DESIGN.md) | 30-entity PostgreSQL + `pgvector` schema |
| [Architecture Decisions (`docs/architecture/ADR.md`)](./docs/architecture/ADR.md) | Key architectural decision records |
| [API Specification (`docs/api/API_SPECIFICATION.md`)](./docs/api/API_SPECIFICATION.md) | Versioned `/api/v1/*` REST contract & JSON envelopes |
| [Security Model (`docs/security/SECURITY_MODEL.md`)](./docs/security/SECURITY_MODEL.md) | Threat model, untrusted repo rules, RBAC & privacy |
| [Testing Strategy (`docs/development/TESTING_STRATEGY.md`)](./docs/development/TESTING_STRATEGY.md) | Unit, integration, security, and benchmark methodology |
| [Development Guide (`docs/development/DEVELOPMENT_GUIDE.md`)](./docs/development/DEVELOPMENT_GUIDE.md) | Local prerequisites and setup conventions |
| [Implementation Roadmap (`docs/development/IMPLEMENTATION_ROADMAP.md`)](./docs/development/IMPLEMENTATION_ROADMAP.md) | Detailed breakdown of Phases 0–10 |
| [Production Deployment (`docs/development/PRODUCTION_DEPLOYMENT.md`)](./docs/development/PRODUCTION_DEPLOYMENT.md) | Production security checklist and Compose operations |
| [Cloud Deployment Guides (`docs/deployment/`)](./docs/deployment/GOOGLE_CLOUD_DEPLOYMENT_GUIDE.md) | Phase 11 Firebase App Hosting, GCP `europe-west4`, env, ops & rollback runbooks |
| [Private Beta Security Checklist (`docs/security/PRIVATE_BETA_SECURITY_CHECKLIST.md`)](./docs/security/PRIVATE_BETA_SECURITY_CHECKLIST.md) | Pre-launch controls for Private Beta rollout |
| [Research Methodology & Phase 9 Report (`docs/research/PHASE9_EVALUATION_REPORT.md`)](./docs/research/PHASE9_EVALUATION_REPORT.md) | B.Sc. research questions, ground-truth benchmark results & limits |
