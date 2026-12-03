# CODEMIND AI — Phase 10 Application Security Assessment (Workstream 10.7)

**Assessment Date:** 2026-12-03  
**Evaluated Baseline:** `82ce6bf` (`main`)  
**Methodology:** Manual static security audit, automated regression suites (`pytest tests -v`: 63 passed), real-browser cross-tenant Playwright tests (`tests/e2e/codemind.e2e.spec.ts`), and `pnpm audit --prod` dependency analysis.  
**Core Invariant:** Uploaded and connected repositories are treated strictly as **untrusted data** and are never executed (`eval`, `exec`, `npm install`, `python` script execution) inside the API or worker runtimes.

---

## 1. Security Domain Verification Matrix

| Security Domain | Controls Verified in Source Code | Evidence / Test Coverage | Residual Risk |
| :--- | :--- | :--- | :--- |
| **Authentication & Password Hashing** | Argon2id password hashing (`core/security.py`), SHA-256 hashed auth tokens (`auth_tokens`), `APP_ENV=production` suppression of `DEV_EXPOSE_AUTH_TOKENS` | `test_phase1_security.py`, `test_phase9_security_and_benchmarks.py`, Playwright Test `A` | Outbound SMTP unconfigured (`KI-003`) |
| **Auth Brute-Force & Rate Limiting** | `SlidingWindowRateLimiter` (`core/rate_limit.py`) returning HTTP `429 RATE_LIMIT_EXCEEDED` + `Retry-After` on `/register`, `/login`, `/password-reset/request` | **Remediated in `8f9aafd`**; verified in `test_phase10_hardening.py` | In-memory buckets are per-API-process; multi-replica deployments should front with Redis/Ingress limits |
| **Session Management & CSRF** | Short-lived HS256 JWT + rotating HttpOnly refresh cookies (`SameSite=Lax`, `COOKIE_SECURE`) + double-submit `X-CSRF-Token` validation + `downloadBlob` `401` refresh retry | `test_phase1_api_auth_rbac.py`, `apps/web/src/lib/api.ts`, Playwright Tests `A` & `F` | Ensure `COOKIE_SECURE=true` behind HTTPS termination in production |
| **Authorization & Tenant Isolation** | `CurrentUser` + `get_workspace_access` / `get_authorized_project` enforced server-side on all workspace, project, repository, analysis, AI, and report endpoints | Integration tests Phases 1–8 + Playwright Test `G` (`403` confirmed on cross-tenant API & UI routes) | None identified |
| **CORS & XSS** | Explicit origin list (`CORS_ORIGINS`), method/header allowlists (`main.py`), React/Next.js auto-escaping (zero `dangerouslySetInnerHTML`) | Inspected `apps/api/src/codemind_api/main.py` & `apps/web/src` | Keep `CORS_ORIGINS` strictly narrowed in production |
| **SQL Injection** | Parameterized SQLAlchemy 2.x ORM queries and bound vector parameters (`cast(embedding, Vector(1536)).cosine_distance(...)`) | `ai_service.py`, `test_phase10_hardening.py` | None identified |
| **SSRF & URL Path Injection** | `parse_github_target` (HTTPS `github.com` only), `validate_github_ref` traversal/query guard + redirect host allowlist (`_ALLOWED_REDIRECT_HOSTS`); `validate_model_name` allowlist (`^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$`) across LLM adapters & API config | **Remediated in `8f9aafd`**; verified in `test_phase2_ingestion.py`, `test_phase6_ai_core.py`, `test_phase10_hardening.py` | Live external GitHub/LLM calls remain unexecuted locally |
| **File Uploads, Archives & Path Traversal** | Streaming upload cap (`MAX_UPLOAD_SIZE_MB`), ZIP signature validation, Zip Slip / drive / `..` / symlink rejection, `>100x` ratio & size/file count caps (`archive.py`), `.resolve()` guard on file reads | `test_phase2_ingestion.py`, `test_phase2_ingestion_api.py`, Playwright Test `B-F` (corrupted archive rejected) | None identified |
| **Secret Hygiene & Error Handling** | `redact_sensitive_snippet` masks tokens prior to DB storage; Fernet encryption (`APP_ENCRYPTION_KEY`) for provider keys; global `unhandled_error_handler` returns clean JSON `500` without tracebacks | `test_phase4_security_api.py`, `test_phase6_copilot_api.py`, `test_phase10_hardening.py` | Ensure `APP_ENCRYPTION_KEY` & `JWT_SECRET_KEY` are rotated cleanly on deploy |
| **AI Prompt Injection & Data Egress** | Default `allow_code_egress=false` (`AI_ALLOW_EXTERNAL_EGRESS_DEFAULT`), prompt `<untrusted_repository_context>` fencing, post-generation citation validation against indexed file bounds | `test_phase6_ai_core.py`, Playwright Test `E` | None identified within grounded RAG layer |
| **Container & Worker Isolation** | `shell=False` subprocess execution, pinned `Semgrep` + `osv-scanner` (`v2.7.1`) in `worker.Dockerfile`, `SEMGREP_SEND_METRICS=off`, non-root `codemind`/`node` container users, service healthchecks | Inspected `infrastructure/docker/*`, `docker-compose.yml`, `semgrep_adapter.py`, `osv_adapter.py` | Real Linux container execution pending CI/Docker run (`Workstreams 10.3–10.4`) |
| **Frontend Production Dependencies** | `pnpm-workspace.yaml` pins `postcss >= 8.5.23`, eliminating all 4 `postcss` high/moderate advisories | `pnpm audit --prod` (`8f9aafd`) | **1 High Advisory Remaining:** `zod < 4.6.6` (`GHSA-mrhx-c7xc-m3w5`) — `zod@3.24.x` stays in place because `4.x` is a major breaking version (`P2` scheduled) |

---

## 2. Prioritized Findings & Remediation Ledger

### Critical / High Findings — Status: `REMEDIATED`
1. **`[P0-1]` GitHub `ref` Path Interpolation & Unvalidated Redirects:** Fixed in `8f9aafd` via `validate_github_ref` + `urllib.parse.quote` + `_validate_redirect_response` domain allowlist (`github_connector.py`). Verified by unit tests (`test_phase2_ingestion.py`).
2. **`[P0-2]` Gemini `model_name` URL Path Interpolation:** Fixed in `8f9aafd` via strict `validate_model_name` allowlist enforced in both `packages/ai-core/src/ai_core/providers.py` and API `update_workspace_ai_config` (`ai_service.py`). Verified in `test_phase6_ai_core.py` and `test_phase10_hardening.py`.
3. **`[P0-3]` Non-Idempotent Celery Task Retries & Stage Attribution:** Fixed in `8f9aafd` via `_reset_run_artifacts`, `_start_stage_job`, `_mark_stage_failed`, and deferred archive unlinking (`tasks.py`, `ingestion_pipeline.py`). Verified in `test_phase10_hardening.py`.
4. **`[P1-3]` Missing Auth Brute-Force Rate Limiting:** Fixed in `8f9aafd` via `SlidingWindowRateLimiter` on `/register`, `/login`, `/password-reset/request` (`routers/auth.py`). Verified in `test_phase10_hardening.py`.

### Medium / Open Dependency Findings — Status: `PARTIAL / TRACKED`
5. **`[P2-2]` Frontend Dependency Advisories (`pnpm audit --prod`):**
   - `postcss` advisories (4 total: 2 high, 2 moderate) **remediated in `8f9aafd`** via `pnpm-workspace.yaml` override (`postcss: ">=8.5.23"`).
   - `zod < 4.6.6` high-severity memory-exhaustion advisory (`GHSA-mrhx-c7xc-m3w5`) remains open because migrating `zod@3.x` -> `zod@4.x` requires breaking schema API verification across `@codemind/shared` and `@codemind/web`. Mitigation: backend Pydantic validators enforce strict payload bounds (`Field(max_length=...)`) on all REST inputs independently of client Zod validation.
6. **`[P1-1 / P1-2]` Live Linux Docker / Postgres / Semgrep / OSV Execution:** Container hardening (`non-root`, `healthcheck`, `semgrep`, `osv-scanner`) applied in `8f9aafd`; runtime verification executed via dedicated CI / Linux runner workflow (`Workstreams 10.3–10.4`).
