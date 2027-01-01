# Stage 11B.5 — Complete Integration Architecture & Product Capability Audit

- **Date:** 2026-12-31
- **Branch:** `feat/stage-11b5-integration-verification` (branched from `main` `ecccc5723230e5d91c8ab9f8df2f6edc87b14bde`)
- **Classification Taxonomy:** `LIVE VERIFIED` · `LOCAL VERIFIED` · `MOCK VERIFIED` · `PARTIALLY IMPLEMENTED` · `UNIMPLEMENTED` · `BLOCKED` · `FAILED`

## 1. Phase B — End-to-End Integration Architecture Trace (19 Integrations)

| # | Integration | Frontend → Endpoint → Service → Provider/Store → DB → UI | Status | Notes / Defects Found |
| :---: | :--- | :--- | :---: | :--- |
| 1 | GitHub connector (public REST + zipball) | `/projects/[id]` → `POST /github/inspect`, `/repositories/github` → `repository_service` → `GitHubConnector` → `repositories`/`repository_commits`/`analysis_runs` → Explorer/Analysis | **LIVE VERIFIED** | Verified on `Backend-1` @ `36dbce05` (`258.09s`, `15/15` checks). Added transient `httpx.TransportError` retry. Private PAT = `BLOCKED`; OAuth/App = `UNIMPLEMENTED`. |
| 2 | Repository inspection & import | `/projects/[id]` → `inspect_github_repository` / `connect_github_repository` → `GitHubConnector` → `Repository` + `AnalysisRun` | **LIVE VERIFIED** | Duplicate import creates distinct `Repository` row (documented). |
| 3 | Archive processing | `/projects/[id]` → `POST /repositories/upload` → `safe_extract_zip` → `snapshots/<run_id>` → `repository_files` → Explorer | **LOCAL VERIFIED** | Zip Slip, symlink, bomb, and invalid format rejected (`21` unit tests + E2E). |
| 4 | SMTP email transport | Auth/Workspace flows → `email_service.py` → `disabled`/`memory`/`file`/`smtp` → RFC-5321 | **LOCAL VERIFIED** (`EXT-2` **BLOCKED**) | Loopback SMTP + `.eml` capture verified. External sandbox/inbox unconfigured (`verify_external_smtp.py` ready). |
| 5 | Email verification | `/register` & `/verify-email` → `auth_service.register_user` / `verify_email` → `auth_tokens` → `users.is_verified` | **LOCAL VERIFIED** | Prod hides `dev_verification_token`; single-use & invalid token guards verified. |
| 6 | Password recovery | `/forgot-password` → `request_password_reset` / `confirm_password_reset` → `auth_tokens` + `sessions` revoked + alert email | **LOCAL VERIFIED** | Single-use, expiry, session revocation verified (`test_email_workflows.py`). |
| 7 | Workspace invitations | `/workspaces/[id]` → `add_workspace_member` → `email_templates.render_workspace_invitation_email` → `workspace_members` | **LOCAL VERIFIED** | Sends notification to existing registered users; external inbox `BLOCKED`. |
| 8 | Gemini provider | `/workspaces/[id]` AI config → `ai_service` → `GeminiProvider` → `ai_messages` → `/analysis/[runId]/copilot` | **MOCK VERIFIED** / Live **BLOCKED** | `GEMINI_API_KEY` absent. `max_retries=0` guard added; opt-in harness ready. |
| 9 | Claude provider | Same → `ClaudeProvider` → `ai_messages` | **MOCK VERIFIED** / Live **BLOCKED** | `ANTHROPIC_API_KEY` absent; paid MTok API. |
| 10 | OpenAI provider | Same → `OpenAIProvider` → `ai_messages` | **MOCK VERIFIED** / Live **BLOCKED** | `OPENAI_API_KEY` absent; paid MTok API. |
| 11 | `LOCAL_EXTRACTIVE` retrieval | `/analysis/[runId]/copilot` → `run_copilot_agent` → `_local_grounded_node` → `ai_messages` (`provider="LOCAL_EXTRACTIVE"`) | **LOCAL VERIFIED** | Zero egress; fixed misleading header badge when egress enabled without key/disabled. |
| 12 | Repository embeddings | `ingestion_pipeline` `EMBED` stage → `chunk_repository_files` + `embed_text_deterministic` (`1536`-dim) → `code_embeddings` | **LOCAL VERIFIED** | Also `pgvector` `<=>` cosine pushdown live-verified on Linux CI (`52977891620`). |
| 13 | RAG orchestration | `run_copilot_agent` (LangGraph `StateGraph`: retrieve → route → LLM/local → verify_citations) | **LOCAL VERIFIED** | `<untrusted_repository_context>` fencing verified (`test_ai_provider_contracts.py`). |
| 14 | Provider selection | `PUT /workspaces/{id}/ai-config` → Fernet-encrypted `provider_configurations` → `copilot/page.tsx` | **LOCAL VERIFIED** | Fixed `externalReady` UI badge check (`allow_code_egress && has_api_key && is_enabled`). |
| 15 | Provider fallback | `_route_policy` falls back to `local_grounded` unless `require_external_llm=True` | **LOCAL VERIFIED** | Explicit `Local Grounded` vs `External LLM` per-message badge added. |
| 16 | Citation generation & bounds | `_verify_citations_node` → strips nonexistent paths, clamps line numbers → `CodeEvidenceLink` | **LOCAL VERIFIED** | Verified in `test_ai_provider_contracts.py` & `run_benchmarks.py`. |
| 17 | Token accounting | `LLMResponse.prompt_tokens` / `completion_tokens` → `ai_messages` → UI message metadata | **MOCK VERIFIED** | `0 / 0` in `LOCAL_EXTRACTIVE`; live token counts pending `EXT-4`. |
| 18 | Background analysis jobs | `repository_service._dispatch_ingestion_job` → inline `BackgroundTasks` (local) / Celery+Redis (CI/prod) | **LOCAL VERIFIED** + **LIVE CI VERIFIED** | Linux `main` Run `52977891620` verified Celery `pong` + `1 passed in 2.68s`. |
| 19 | Storage abstractions | `storage.py` (`LocalStorageBackend` / `GCSStorageBackend`) | **LOCAL VERIFIED** / GCS **MOCK VERIFIED** | Live GCS bucket paused (`EXT-1`, `₦0`). |

## 2. Defects Found & Fixed in Phase B

1. **`copilot/page.tsx` Misleading Provider Badge:** Header badge showed external provider name whenever `allow_code_egress=true` even if `has_api_key=false` or `is_enabled=false`. Fixed to check `externalReady = allow_code_egress && has_api_key && is_enabled` and added per-message **`Local Grounded`** / **`External LLM`** badges.
2. **`providers.py` / `copilot_agent.py` Unbounded Retry Option:** `build_provider_adapter` and `CopilotAgentInput` did not expose `max_retries`. Added `max_retries: int = 2` so live harnesses enforce `max_retries=0`.
3. **`github_connector.py` No Transient Transport Retry:** Added bounded `max_retries=2` on `httpx.TransportError` (`45s` timeout), never retrying `401`/`403`/`404`.

## 3. Phase F — 20-Capability Product Validation Matrix

| # | Capability | Input | Expected | Actual | Evidence | Limitations | Failure Handling | Status |
| :---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| 01 | Repository upload | Valid/invalid ZIP | Indexed files; invalid rejected | Passed (`21` unit + E2E) | `test_phase2_ingestion.py` | `.zip` only | `400`/`413` envelope | **LOCAL VERIFIED** |
| 02 | GitHub import | Public URL + SHA | Metadata, zipball, 6-stage run | Passed (`Backend-1` @ `36dbce05`) | `GITHUB_LIVE_INTEGRATION_REPORT.md` | Public unauth only; dup creates new row | `400`/`404`/`GITHUB_NETWORK_ERROR` | **LIVE VERIFIED** (public) |
| 03 | Language detection | JS/TS/Python/mixed | Accurate tier & frameworks | `127` TS, `5` JS (`Express`) live | `verify_live_github.py` | AST full for JS/TS/PY only | Unsupported marked `PARTIAL`/`DETECTED_ONLY` | **LIVE VERIFIED** |
| 04 | Architecture mapping | Indexed AST | Nodes & edges + gold path | `132` nodes, `204` edges live | `verify_live_github.py`, E2E | Heuristic layer labels | Empty repo handled | **LIVE VERIFIED** |
| 05 | Dependency visualization | Imports + manifests | Graph, cycles, hotspots | Passed (`run_benchmarks` `1.0`, E2E) | `E2E-B-F`, `run_benchmarks.py` | Unused heuristic labeled | `403` cross-tenant | **LOCAL VERIFIED** |
| 06 | Code quality analysis | JS/TS/PY files | LOC, complexity, duplication | Passed (`Backend-1` + E2E) | `verify_live_github.py`, E2E | Heuristic maintainability | Parse errors logged | **LOCAL VERIFIED** |
| 07 | Defensive security | Seeded fixtures | `CUSTOM_RULE` + Semgrep/OSV | `1` finding live; CI `Semgrep 1.190.0` & `OSV 2.7.1` | `main` Run `52977891620` | Semgrep/OSV absent on Windows | `TOOL_UNAVAILABLE` explicit | **LIVE CI VERIFIED** |
| 08 | Technical debt | Quality + security | Prioritized `is_estimate=true` | `64` items live on `Backend-1` | `verify_live_github.py`, E2E | Effort hours are heuristic | Marked `is_estimate` | **LOCAL VERIFIED** |
| 09 | API doc extraction | FastAPI/Express/etc. | Routes + OpenAPI/MD | `4` endpoints live; `<inline>` fixed | `verify_live_github.py`, E2E | Static decorator/regex only | Unknowns flagged | **LOCAL VERIFIED** |
| 10 | Database ER diagram | SQLAlchemy/Prisma/SQL | Declared vs inferred edges | `3` entities, `1` declared FK live; `ErSkipArcEdge` | `verify_live_github.py`, `KI-010` | Inferred FKs dashed/heuristic | Empty DB safe | **LOCAL VERIFIED** |
| 11 | Refactoring recs | Static + security | Anchored cards w/ source | `60` recs live on `Backend-1` | `verify_live_github.py`, E2E | Rule-based templates | Empty filter safe | **LOCAL VERIFIED** |
| 12 | Test suggestions | Gaps + routes | Starter `pytest`/`vitest` | `40` gaps live on `Backend-1` | `verify_live_github.py`, E2E | Not runtime coverage | Never executes target code | **LOCAL VERIFIED** |
| 13 | AI Copilot | Grounded Q&A | Cited answer + egress guard | `LOCAL_EXTRACTIVE` pass; LLM mock pass | `test_ai_provider_contracts.py`, E2E | Live LLM `EXT-4` blocked | `403` when egress off & required | **LOCAL VERIFIED** / LLM **MOCK** |
| 14 | Analysis history | Repeat runs | Distinct persisted snapshots | Reanalysis `COMPLETED` live | `verify_live_github.py` | Local SQLite dev fallback | Failed stage recorded | **LIVE VERIFIED** |
| 15 | Analysis comparison | Run A vs B | Diff + `unassessed_findings` | Passed both directions | `test_phase11_reporting_and_diff.py` | Missing scanner != resolved | Cross-project rejected | **LOCAL VERIFIED** |
| 16 | Report export | Completed run | 13-sec Web, MD, editorial PDF | Valid `%PDF-` + page numbers | `test_phase11_reporting_and_diff.py`, E2E | Text/table PDF only (`KI-013`) | Cross-tenant `403` | **LOCAL VERIFIED** |
| 17 | Workspace collaboration | Owner/Admin/Dev/Viewer | Rename, roles, last-owner, audit | Passed RBAC + `403` isolation | `test_functional_parity_api.py`, E2E-G | Invite requires existing user | Last-owner guard | **LOCAL VERIFIED** |
| 18 | Auth & accounts | Register/verify/reset | Argon2id, JWT, HttpOnly, CSRF | Passed local & Linux E2E | `E2E-A`, `test_phase1_api_auth_rbac.py` | Invite gate optional | `401`/`403`/`429` rate limit | **LOCAL VERIFIED** |
| 19 | Email workflows | 4 branded templates | HTML/text, loopback SMTP | Passed loopback & `.eml` capture | `test_email_workflows.py` | External inbox `EXT-2` blocked | Unreachable SMTP -> `FAILED` | **LOCAL VERIFIED** |
| 20 | Responsive navigation | `320px–1920px` | `0` overflow, `Ctrl+K`, brand | `overflowCount: 0`, `cls: 0.0012` | `verify_responsive_ui.mjs`, E2E | `next lint` deprecation note | Unknown slug -> `404` | **LOCAL VERIFIED** |
