# Stage 11B.5.1 — Integration Reliability & Recovery Report

- **Date:** 2026-12-31
- **Branch:** `feat/stage-11b5-integration-verification` (over preserved Stage 11B.5 commits `5e2b3a0`..`de7364e`)
- **Expenditure / External Calls:** **₦0** / **`0`** paid or external email/LLM calls

## 1. C1 — Intentional Duplicate GitHub Import Policy

**Change:** [`apps/api/src/codemind_api/services/repository_service.py`](../../apps/api/src/codemind_api/services/repository_service.py) (`connect_github_repository`)
- **Same `project_id` + same `remote_url` + same `default_branch`/ref:** **Reuses** the existing `Repository` record (avoiding duplicate repository metadata rows), updates `visibility`, emits audit action `REPOSITORY_GITHUB_REANALYZED` (`reused_existing_repository: true`), and creates a **new `AnalysisRun`** so 100% of historical runs remain preserved.
- **Same URL + different ref/branch (same project):** Creates an independent `Repository` record.
- **Same URL + same ref in a different project (same or other workspace):** Creates an independent `Repository` record (strict project/workspace isolation).
- **Regression Coverage:** `tests/integration/test_github_connector_verification.py` verifies all three cases (`res2.repository.id == res1.repository.id`, `res3.repository.id != res1.repository.id`, `res4.repository.id != res1.repository.id`, and `{run1, run2}` preserved).

## 2. C2 — Large Archive Streaming, Timeout & Cleanup Hardening

**Change:** [`packages/analysis-core/src/analysis_core/ingestion/github_connector.py`](../../packages/analysis-core/src/analysis_core/ingestion/github_connector.py) (`download_zipball`)
- Added separate `download_timeout_seconds: float = 90.0` for archive streaming.
- Added sibling staging file `dest_zip.with_name(f"{dest_zip.name}.part")`, atomically promoted via `part_path.replace(dest_zip)` ONLY after full transfer succeeds.
- Added bounded `max_retries=2` retry loop on transient `httpx.TransportError` (never retrying `401`/`403`/`404`).
- Added optional `cancel_check: Callable[[], bool] | None` raising `GITHUB_DOWNLOAD_CANCELLED`.
- Guaranteed `part_path.unlink(missing_ok=True)` on size overflow (`ARCHIVE_TOO_LARGE`), cancellation, transport failure, or unexpected error.
- **Security Preserved:** All `safe_extract_zip` checks, redirect host allowlist (`api.github.com`, `codeload.github.com`, `github.com`, `www.github.com`), and non-execution of untrusted repository code remain enforced.
- **Regression Coverage:** Tested transient retry recovery (`2` attempts, no leftover `.part`), `ARCHIVE_TOO_LARGE` cleanup, and `GITHUB_DOWNLOAD_CANCELLED` cleanup.

## 3. C3 — Dependency API Contract Reconciliation

**Finding:** `/api/v1/analysis-runs/{id}/dependencies` intentionally returns `DependenciesPayloadOut` (`apps/api/src/codemind_api/schemas/analysis.py`) with canonical keys:
`declared_dependencies`, `nodes`, `edges`, `circular_dependencies`, `max_dependency_depth`, `coupling_hotspots`.
The Stage 11B.5 discrepancy (`0`/`0`) originated solely from outdated key names (`dependencies`/`internal_edges`/`coverage`) inside `scripts/verify_live_github.py` — the API, frontend graph, and exported reports already matched the canonical schema.
- **Fix:** Updated `scripts/verify_live_github.py` to read canonical `DependenciesPayloadOut` keys and `scanners` statuses; added explicit API contract assertions in `tests/integration/test_github_connector_verification.py`.

## 4. Phase D — Real OS Subprocess Restart Persistence Verification

**Test:** [`tests/integration/test_process_restart_persistence.py`](../../tests/integration/test_process_restart_persistence.py)
- Distinct from Stage 11B.5 same-process session recreation: spawned **two separate OS `uvicorn` child processes** (`PID #2 != PID #1`) against a disposable `tmp_path` SQLite DB (Alembic `0001`–`0008`) and `STORAGE_ROOT` (owner dev DB untouched).
- Process #1 registered user, created workspace/project, uploaded `public_sample_repo.zip`, completed analysis, recorded architecture/dependency/security counts & persisted a report, then terminated cleanly (`returncode is not None`).
- Process #2 booted fresh on a new port, authenticated, reopened the same repository, confirmed exact equality of architecture nodes/edges, `declared_dependencies`/dependency edges, security findings, and persisted report, then executed reanalysis and confirmed **both historical `AnalysisRun` IDs remained preserved**.
- **Result:** **`1 passed, 17 warnings in 109.49s`**. *(PostgreSQL/pgvector/`Redis`/`Celery` container persistence remains separately verified in hosted Linux CI.)*

## 5. Phase E — AI Copilot Reliability & Transparency

**Changes:** `packages/ai-core/src/ai_core/copilot_agent.py` & `apps/web/src/app/analysis/[runId]/copilot/page.tsx`
- Added explicit **`insufficient_evidence`** detection (`not chunks` or `max(retrieval_score) <= 0.0`) returning an honest abstention message and preventing `_verify_citations_node` from backfilling unrelated citations.
- Clarified prose explicitly: `Local Extractive Summary (Deterministic, Not a Generative LLM)`.
- UI badge updated to **`Local Extractive (No LLM)`** vs **`External LLM`** and renders an honest notice (`No verified source citations matched this response.`) when `citations.length === 0`.
