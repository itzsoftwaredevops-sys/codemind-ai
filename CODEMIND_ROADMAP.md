# CODEMIND AI — Project Roadmap

**Tagline:** *"Understand. Analyze. Visualize. Secure. Modernize."*

> Detailed workstream specifications live in [`docs/development/IMPLEMENTATION_ROADMAP.md`](./docs/development/IMPLEMENTATION_ROADMAP.md), and independent verification statuses are audited in [`docs/audit/PHASE10_CODEBASE_AUDIT.md`](./docs/audit/PHASE10_CODEBASE_AUDIT.md).

## Phase Overview

| Phase | Title | Status | Gate / Verification Basis |
| :--- | :--- | :--- | :--- |
| Phase 0 | Project Discovery & Foundation | `COMPLETE` | Monorepo layout, architecture/research docs, Docker/CI config, `verify_env.py` |
| Phase 1 | Frontend, Authentication & Workspace | `COMPLETE` | Argon2id/JWT/CSRF Auth, RBAC, Workspaces, Projects, Landing & Shell UI |
| Phase 2 | Repository Ingestion | `COMPLETE` | Hardened ZIP upload, GitHub REST connector, indexing, Celery/worker jobs, Explorer UI |
| Phase 3 | Static Analysis Engine | `COMPLETE` | Tree-sitter & Python AST adapters, NetworkX dependency graph, complexity/duplication |
| Phase 4 | Security & Technical Debt | `COMPLETE` | `CUSTOM_RULE` SAST, redaction, Semgrep/OSV subprocess adapters, triage & tech debt |
| Phase 5 | Architecture, API & Database Intelligence | `COMPLETE` | Interactive React Flow graphs, multi-framework API routes, ER schema extraction |
| Phase 6 | AI Repository Copilot | `COMPLETE` | Multi-provider LLM adapters, `LOCAL_EXTRACTIVE`, embeddings, LangGraph citation checks |
| Phase 7 | Engineering Recommendations | `COMPLETE` | Refactoring suggestions, testing scaffolds, change-impact blast radius, 4-wave roadmap |
| Phase 8 | Reporting & Collaboration | `COMPLETE` | 13-section Web/MD/PDF reports, snapshot comparison, workspace/admin audit trails |
| Phase 9 | Research Evaluation & Production Readiness | `COMPLETE` | Labeled ground-truth benchmarks (`F1=1.0`), `PHASE9_EVALUATION_REPORT.md`, deployment guide |
| **Phase 10** | **Production Hardening, Verification & Release Candidate** | **`COMPLETE`** | Codebase audit (`10.1`), docs (`10.2`), live Postgres/`pgvector`/Redis/Celery & Docker `Semgrep`/`OSV-Scanner` CI (`47128551348`), Playwright E2E, `P0`–`P2` fixes, `100`–`5,000`-file benchmarks, `v1.0.0-rc.1` |
| **Phase 11 (11A–11B)** | **Cloud Deployment Prep & Private Beta Readiness** | **`IN_PROGRESS`** | Stage 11A deployment assessment + Stage 11B GCS storage backend, `/api/v1/ready`, JSON logging, Firebase App Hosting (`apphosting.yaml`), same-origin proxy, Private Beta gate, and GCP CI/CD runbooks ready; **Stage 11C live provisioning awaits owner sign-off** |

> **Verification Note:** Phases 0–9 are code-complete and verified under SQLite + inline tasks + mocked external transports (`51 passed`, `next build` green). Live PostgreSQL `pgvector`, Redis/Celery runtime retries, live `semgrep`/`osv-scanner` execution, Playwright browser E2E, and security/scale hardening are the explicit gates of **Phase 10**.

## Phase 0–3 Checklists (Reconciled)

- [x] **Phase 0:** Monorepo structure (`apps/*`, `packages/*`), living governance documents, `docs/` specifications, `.env.example`, `docker-compose.yml`, CI workflows, `scripts/verify_env.py`
- [x] **Phase 1:** SQLAlchemy 2.x + Alembic `0001_phase1` identity/workspace/project/audit models, Argon2id + JWT + HttpOnly refresh rotation + CSRF protection, RBAC & tenant isolation, Next.js 15 dark-first shell
- [x] **Phase 2:** Hardened ZIP extractor (`safe_extract_zip`), read-only GitHub REST connector, language/framework detectors, Celery pipeline skeleton (`0002_phase2`), Repository Explorer UI
- [x] **Phase 3:** `PythonAdapter` & `JsTsAdapter`, NetworkX internal dependency graph, complexity/maintainability/duplication metrics (`0003_phase3`), `/dependencies` & `/quality` UI pages

## Phase 4 Checklist

- [x] Controlled `SemgrepScannerAdapter` & `OsvScannerAdapter` subprocess wrappers (`shell=False`, timeout, explicit `TOOL_UNAVAILABLE`/`ERROR` coverage tracking)
- [x] Deterministic `CUSTOM_RULE` AST & secret hygiene scanner with `redact_sensitive_snippet` masking
- [x] Prioritized Technical Debt register (`build_technical_debt_register`) with explicit `is_estimate = True` effort ranges
- [x] Alembic migration `0004_phase4` (`security_findings`, `technical_debt_items`) + worker `SECURITY` stage
- [x] REST endpoints `/api/v1/analysis-runs/{run_id}/security`, `/api/v1/security-findings/{finding_id}`, and `/api/v1/analysis-runs/{run_id}/technical-debt`
- [x] Security Findings triage UI & Technical Debt Register UI (`/security`, `/technical-debt`, `/analysis/[runId]/*`)

## Phase 5 Checklist

- [x] Deterministic API endpoint extractor (`extract_api_endpoints`) for FastAPI, Flask, Django, Express, NestJS, and Next.js App Router with confidence scores and OpenAPI 3.1 + Markdown doc generators
- [x] Deterministic Database schema & ER relationship extractor (`extract_database_schema`) for SQLAlchemy ORM, Prisma, and SQL DDL distinguishing declared foreign keys (`is_declared = True`) vs heuristic inferences (`is_declared = False`)
- [x] Alembic migration `0005_phase5` (`api_endpoints`, `database_entities`, `database_relationships`, `documentation_records`) + worker `API_DB` stage
- [x] REST endpoints `/api/v1/analysis-runs/{run_id}/architecture`, `/api-endpoints`, `/api-endpoints/export`, and `/database-schema`
- [x] Interactive React Flow (`@xyflow/react`) Architecture Diagram & Database ER Diagram canvases + API Intelligence Explorer UI (`/architecture`, `/api-intelligence`, `/database-schema`, `/analysis/[runId]/*`)

## Phase 6 Checklist

- [x] Provider-independent LLM adapters (`GeminiProvider`, `ClaudeProvider`, `OpenAIProvider`) in `packages/ai-core` plus `LOCAL_EXTRACTIVE` no-egress mode
- [x] AST/symbol-aware repository code chunker with secret redaction and 1536-d vector embeddings (`EmbeddingVector`: `pgvector` on PostgreSQL, JSON on SQLite)
- [x] LangGraph `StateGraph` Copilot pipeline (`run_copilot_agent`) with system/data prompt fencing, privacy egress enforcement, and repository-bounded citation verification
- [x] Alembic migration `0006_phase6` (`provider_configurations`, `code_embeddings`, `ai_conversations`, `ai_messages`) + Fernet encryption (`APP_ENCRYPTION_KEY`) + worker `EMBED` stage
- [x] REST endpoints `/api/v1/workspaces/{id}/ai-config`, `/projects/{id}/conversations`, and `/conversations/{id}/messages` with owner-only egress RBAC and token usage tracking
- [x] Interactive Copilot Q&A chat UI (`/copilot`, `/analysis/[runId]/copilot`) and Workspace AI privacy & encrypted key settings (`/workspaces/[workspaceId]`)

## Phase 7 Checklist

- [x] Evidence-backed Refactoring Recommendation engine (`generate_refactoring_recommendations`) covering complexity, cycles, high coupling, duplication, and security hardening
- [x] Testing Gap detector & framework-appropriate starter test scaffold generator (`generate_testing_recommendations`) with symbol-accurate coverage checks
- [x] Static & heuristic Change-Impact blast radius analyzer (`analyze_change_impact`) computing direct/transitive dependents, impacted API routes, security context, and test targets
- [x] 4-wave Modernization Roadmap builder (`build_modernization_roadmap`) with heuristic planning estimates (`is_estimate = True`) and Markdown export
- [x] Alembic migration `0007_phase7` (`refactoring_recommendations`, `test_recommendations`), worker persistence, REST endpoints, and interactive 4-tab Modernization UI (`/recommendations`, `/analysis/[runId]/recommendations`)

## Phase 8 Checklist

- [x] 13-section engineering assessment report engine (`build_assessment_report_data`) with Web, Markdown (`.md`), and binary multi-page PDF (`fpdf2`) exporters
- [x] Cross-commit / cross-run snapshot comparison engine (`compare_analysis_snapshots`) diffing added/modified/removed files, metrics, dependencies, and resolved vs new security fingerprints
- [x] Alembic migration `0008_phase8` (`reports`), worker `REPORT` pipeline stage, and endpoints `/api/v1/analysis-runs/{id}/reports`, `/reports/{id}/export`, `/projects/{id}/history/compare`, `/workspaces/{id}/audit-logs`, `/admin/audit-logs`, `/admin/jobs`
- [x] Workspace collaboration (`DELETE /workspaces/{id}/members/{uid}`, Workspace Audit Trail viewer) and Web/PDF/MD Reports + Snapshot Comparison UI (`/reports`, `/analysis/[runId]/reports`, `/projects/[projectId]/compare`)

## Phase 9 Checklist

- [x] Labeled ground-truth benchmark repositories (`py_fastapi_service`, `ts_express_prisma`, `js_mixed_controls`) under `tests/benchmarks/`
- [x] Reproducible empirical benchmark runner (`scripts/run_benchmarks.py`) computing RQ1–RQ3 Precision/Recall/F1, citation validity, hallucination rejection, and stage latency (`docs/research/evidence/benchmark_results_phase9.json`)
- [x] Empirical B.Sc. thesis evaluation summary (`docs/research/PHASE9_EVALUATION_REPORT.md`) & research log update (`CODEMIND_RESEARCH_LOG.md`)
- [x] Dockerfiles updated to install `packages/ai-core`, production hardening test (`tests/integration/test_phase9_security_and_benchmarks.py`), and `docs/development/PRODUCTION_DEPLOYMENT.md`

## Phase 10 Checklist (`COMPLETE — Release Candidate v1.0.0-rc.1`)

- [x] **Workstream 10.1:** Independent codebase & infrastructure audit (`docs/audit/PHASE10_CODEBASE_AUDIT.md`)
- [x] **Workstream 10.2:** Documentation reconciliation (`README.md`, `CODEMIND_*.md`, `docs/development/IMPLEMENTATION_ROADMAP.md`)
- [x] **Workstream 10.3 & 10.4:** Live PostgreSQL/`pgvector`, Redis/Celery worker, and real `Semgrep` (`1.188.0`) + `OSV-Scanner` (`2.7.1`) verified in GitHub Actions Run `47128551348` (`SECURITY_SCANNER_VERIFICATION.md`)
- [x] **Workstream 10.5:** Playwright browser End-to-End suite (`tests/e2e/codemind.e2e.spec.ts`) executed against live FastAPI + Next.js servers (Workflows A–G passed)
- [x] **Workstream 10.6 & 10.7:** `P0`/`P1`/`P2` security & AI hardening (`GitHubConnector`, `GeminiProvider` + LLM retries, auth rate limiting, worker retry idempotency, `pgvector` SQL query pushdown, `postcss` advisories, `PHASE10_SECURITY_ASSESSMENT.md`)
- [x] **Workstream 10.8 & 10.9:** Expanded `100` / `1,000` / `5,000`-file scale benchmarks (`PHASE10_PERFORMANCE_RESULTS.md`), single-pass `indexer.py` optimization, Nginx TLS template, backup/restore scripts (`v1.0.0-rc.1`)

## Phase 11 Checklist (`Controlled Cloud Deployment & Private Beta`)

- [x] **Stage 11A (Infrastructure & Deployment Assessment):** Verified CLI environment, Firebase App Hosting (`europe-west4`), Cloud Run + Worker Pools + Direct VPC Egress compatibility, cost estimate, and risk register in [`docs/deployment/PHASE11_DEPLOYMENT_ASSESSMENT.md`](./docs/deployment/PHASE11_DEPLOYMENT_ASSESSMENT.md)
- [x] **Stage 11B (Configuration & Code Preparation):** Pluggable `LocalStorageBackend` & `GCSStorageBackend`, `/api/v1/ready` readiness probe, Cloud Logging JSON formatter, configurable cookie `Domain`/`SameSite`, `INVITE_ONLY_REGISTRATION` Private Beta gate, Next.js `output: "standalone"` + same-origin `/api/v1/[...path]` proxy, `firebase.json` + `apphosting.yaml`, `api.Dockerfile` Cloud Run boot hardening, WIF CI/CD templates, and operational/security guides
- [x] **Local Cinematic Redesign & Functional Parity Pass (`feat/codemind-ui-functional-parity`, 5 local commits incl. `53e51b6`):** Champagne-gold dark editorial UI, byte-exact brand assets, local `@fontsource` Inter & JetBrains Mono, verified public sample trace (`public-sample.json`), `Ctrl+K` Command Palette, bounded `/workspaces/navigation-summary`, unassessed scanner diffing, white-page editorial PDF, workspace settings & member role controls, `not-found.tsx`, `FitOnResize` mobile DAGs, `0` responsive overflows (`320px–1920px`), preserved manifest integrity (see `docs/ux/REFINEMENT_REPORT.md` and `docs/ux/CANDIDATE_MANIFEST.md`).
- [x] **Stage 11B.2 (Local Residual Defect Remediation, Performance & Verification — Committed as 7 Logical Commits `d8982f6`..`c6c50eb`):** Upgraded `zod` `3.25.76 -> 4.6.7`, added symlink-free Windows portable packager, implemented transactional email service + 4 branded templates verified via loopback RFC-5321 SMTP (`KI-003`; external SMTP `NOT VERIFIED`), reduced landing Desktop CLS `0.099 -> 0.0012` and Reduced-Motion CLS `0.1125 -> 0.0012`, refined ER diagram routing (`ErSkipArcEdge`, `KI-010`), eliminated all `7` `@next/next/no-img-element` warnings via `<BrandImage />` (`KI-011`), resolved first-party Python/Node deprecations (`alembic.ini`, Starlette `422`, `DEP0190`).
- [x] **Stage 11B.2.1 (Candidate Preservation, `pnpm@12.31.0` Pin, Isolated `pip-audit` & PR Prep — Local Only):** Preserved all `7` Stage 11B.2 commits, pinned repository `packageManager` to `pnpm@12.31.0` (`fc796e6`, `pnpm audit --prod` = `0/0/0/0/0`), executed isolated `pip-audit` (`KI-013`), expanded `FUNCTIONAL_MATRIX.md` to `46` rows (`40 PASS`, `6 BLOCKED`), verified all `19` checks incl. `4/4` Playwright E2E (`1.3m` on prod build), and prepared Stage 11B.3 PR plan in `docs/audit/STAGE_11B_2_1_CLOSURE_REPORT.md`.
- [x] **Stage 11B.3 & 11B.3.1 (Linux CI, Security Hardening & Owner Disposition):** `PR #1` CI (`52967997320` / `52967997239` on `4616f3c`) passed `5/5` jobs with `0` annotations (`node24` SHA pins, `0/0/0/0/0` full & prod JS audits, `108/108` Python audit accounting, `KI-013` Option 1 recorded `2026-12-31`, expires `2027-01-30`).
- [x] **Stage 11B.4 (Controlled PR #1 Merge & Academic Baseline Freeze):** Merged `PR #1` cleanly into `main` at `ecccc5723230e5d91c8ab9f8df2f6edc87b14bde` (tree `050dda3606ebeb4120b05b6b1e9025caf0b30d53`); post-merge `main` CI Runs `52977891623` / `52977891620` passed `5/5` jobs (`0` annotations); academic baseline `v1.0.0-rc.2` frozen outside Git (no tag/release published).
- [x] **Stage 11B.5 (External Integration Verification & Research Eval Prep — 6 Commits `5e2b3a0`..`de7364e`):** Public unauthenticated GitHub REST + zipball + full 6-stage pipeline + restart + reanalysis live-verified (`EXT-3a` `PASS`); `EXT-2` / `EXT-3b` / `EXT-4` opt-in harnesses, 20-capability audit, and `docs/research/` Stage 11B.6 specs committed.
- [ ] **Stage 11B.5.1 (Candidate Preservation, Integration Reliability, Research Readiness & Fresh PR CI):** Duplicate-import reuse policy, `.part`-staged zipball streaming/cancellation cleanup, `DependenciesPayloadOut` contract reconciliation, real OS subprocess restart persistence test, `insufficient_evidence` AI abstention, 4-split `DATASET_REGISTRY.json`, citation rubric/worksheet/guide, pushed to PR #2 (`bd3331e`, `5/5` CI green, merged at `df2b025`).
- [x] **Stage 11B.11 (Real-World Copilot Generalization, Dependency & Entry-Point Intelligence — `feat/stage-11b11-real-world-grounding`):** Preserved Stage 11B.10 (`de8a82d`..`50a0392`), merged PR #4 README link (`45cac9b`), implemented & froze `B5` (`555e4ef5`), expanded Python manifest/lockfile parsing (`flask-realworld` `0 -> 45` deps), added 7-category entry-point analyzer, evaluated `B3` vs `B4` vs `B5` on `8` fresh permissive-license public repos (`80` prompts: `B5` `F1=1.0000`, `FP=16/16`, `MRR=0.8600`, `EPS=4/8`, `DEPS=36/36`), generated `10` SVG+PNG charts, audited `18/18` FUD study docs (`PREPARED — NOT CONDUCTED`). Deployment remains **PAUSED (₦0)**.
- [x] **Stage 11B.11.1 (Metric Correction, `B5.2` Python Entry-Points/PEP 735/Caching & Fresh 5-Repo Eval — PR #5 Updated, Not Merged):** Retracted S11 proxy metric flaw (`scripts/research_claim_evaluator.py`, 15-field `AtomicClaimRecord`, S11 semantic status = `NOT_EVALUATED`), froze `B5.2` (`33c35063...`), added static `pyproject.toml`/`setup.cfg`/`setup.py`/PEP 420 entry-point detection (`Top-1 = 5/5`), PEP 735 `[dependency-groups]` parser (`21/22`, `0` promotions), bounded tenant-isolated LRU cache (`maxsize=32`, warm median `37.38 ms` vs `177.82 ms`), ran fresh 5-repo / 50-unique-prompt evaluation (`UNTOUCHED_REAL_WORLD_S11_1`, `DATASET_REGISTRY_V7.json`, `0` human raters), created `DISSERTATION_EVIDENCE_REGISTER.md` & external readiness audit. **PR #5 NOT merged; deployment PAUSED (`₦0`).**
- [ ] **Stage 11B.6 (`IN_PROGRESS` — Local Uncommitted Scientific Evaluation Complete):** Pre-registered RQ1–RQ7 protocol, SHA-256 leakage audit + `DATASET_REGISTRY_V2.json` (`zero_overlap_verified: true`), 3 independent held-out repos, 15 metrics + hand-calculated edge-case tests, 12-prompt `LOCAL_EXTRACTIVE` retrieval/citation/abstention/injection evaluation, 8-trial cold/warm scaling benchmarks, `PREPARED, NOT CONDUCTED` usability study package, and versioned result bundle (`docs/research/evidence/stage-11b6-2027-01-01/`).
- [ ] **Stage 11B.7 (`IN_PROGRESS` — Local Uncommitted Remediation & Untouched Re-Evaluation Complete):** Remediated `KI-014` (`RESOLVED`), `KI-016` (`RESOLVED`), canonical ecosystem taxonomy (`RESOLVED`), and `KI-015` (`PARTIALLY_RESOLVED` — single repo-name token `path_boost` finding on untouched MIT repos). Added `DATASET_REGISTRY_V3.json` (`lukeed/clsx`, `vercel/ms`, `untouched_ts_py_microgrid`), `stage-11b7-2027-01-01` bundle, and FUD usability review checklist (`PREPARED, NOT CONDUCTED`). **Zero commits/pushes/PRs/deploys.**
- [x] **Stage 11B.8 (Evidence-Grounded Abstention & Comparative Evaluation — Local Verified):** Preserved Stages 11B.6 & 11B.7 (`44e8bc1`..`93bd6ca`), traced `KI-015`, froze `B2` (`embeddings.py`, `copilot_agent.py`), reconciled `devDependencies` ground truth in `DATASET_REGISTRY_V4.json`, ran one-shot comparative evaluation (`B0`–`B3`, `6` untouched repos, `60` prompts: `B2` Abstention F1 **`0.9268`**, Citations **`57`** vs `216`, Redundancy **`0`**, `6/6` Phase I automated targets met; `0` external LLM calls, **₦0** spent), generated `5` SVG+PNG charts, completed `7` Stage 11B.8 reports. See [`STAGE_11B_8_COMPARATIVE_RESULTS.md`](./docs/research/STAGE_11B_8_COMPARATIVE_RESULTS.md).
- [x] **Stage 11B.9 (Final Copilot Reliability, Integrity Review & GitHub Consolidation):** Merged PR #2 (`df2b0259c4361c870e2e25b4ab74be3c6748d6de`), reconciled Stage 11B.6–11B.8 raw metrics (`0` arithmetic discrepancies), implemented & froze `B4` (`C1` entity-anchored false-premise, `C2` Python decorator/preamble chunking, `C3` `REPO_METADATA` listing), evaluated `B0`–`B4` on `8` fresh untouched `S9` repos (`80` prompts: `B4` Abst. F1 **`0.8889`**, FP **`13/16`**, Dec **`3/3`**, Meta **`6/8`**, Cov **`0.9184`**, Redund **`0`**), generated `10` SVG+PNG charts, opened research consolidation PR (**not merged, deployment paused, ₦0 spent**).
- [x] **Stage 11B.10 (PR #3 Merge, Real-World Legacy Eval & FUD Study Prep — Uncommitted):** Merged PR #3 (`28a4fbb7`, `5/5` post-merge `main` CI green), froze `codemind-research-baseline-b4-2027`, evaluated frozen `B4` on `5` verified-MIT legacy repos (disclosing real-world abstention gap `F1=0.4615` & `Pipfile` gap), built `18`-doc FUD study package (`PREPARED — NOT CONDUCTED`), blinded human review kit, participant-clustered analysis script, and FYP dossier.
- [ ] **Stage 11C (Controlled Cloud Provisioning & Private Beta Launch):** Blocked on explicit owner authorization to enable paid GCP APIs / Firebase Blaze plan and provision Cloud SQL, Memorystore, GCS, Cloud Run, and App Hosting resources (**PAUSED BY OWNER, ₦0 authorized**).
