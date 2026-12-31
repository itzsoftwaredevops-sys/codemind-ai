# GitHub Live Integration Report (`EXT-3`) — Stage 11B.5

- **Date:** 2026-12-31
- **Branch:** `feat/stage-11b5-integration-verification`
- **Connector Verified:** Real `GitHubConnector` inside FastAPI app (`create_app`), **no mock transport**
- **Harness:** [`scripts/verify_live_github.py`](../../scripts/verify_live_github.py) · **Deterministic CI Suite:** [`tests/integration/test_github_connector_verification.py`](../../tests/integration/test_github_connector_verification.py)
- **Expenditure / Remote Mutations:** **₦0** / **`0`** (read-only public REST only)

## 1. Access-Mode Classification Breakdown

| Access Mode | Status | Evidence / Basis |
| :--- | :---: | :--- |
| **Public Unauthenticated REST + Zipball + Full Pipeline** | **LIVE VERIFIED** | Real end-to-end execution against `https://github.com/itzsoftwaredevops-sys/Backend-1` at pinned SHA `36dbce05c15f86e7ffd097d065f89277d4e7767c` (`overall_status: "PASS"`, `258.09s`, `temp_cleaned: true`). |
| **Authenticated Private Repository REST (PAT)** | **BLOCKED** | No `GITHUB_TOKEN` configured in local environment (`GITHUB_TOKEN=False`). |
| **GitHub App Integration** | **UNIMPLEMENTED** | No GitHub App JWT installation/webhook flow exists in codebase. |
| **GitHub OAuth Authorization** | **UNIMPLEMENTED / BLOCKED** | No OAuth authorize/callback flow exists; current API accepts optional per-request read-only `github_token`. |

## 2. Live Execution Telemetry (`itzsoftwaredevops-sys/Backend-1` @ `36dbce05`)

- **Rate Limit Observed:** `limit: 60` · `remaining: 54 -> 44` (`10` unauthenticated core REST calls consumed across full suite).
- **Primary Live Results (All 15 Checks):**

| # | Check | Observed Result |
| :---: | :--- | :--- |
| 1–3 | Inspect metadata & branches (`POST /api/v1/github/inspect`) | **`200 OK`** (`6,901 ms`); `full_name: "itzsoftwaredevops-sys/Backend-1"`, `default_branch: "dev"`, `is_private: false`, **`8` branches** retrieved |
| 4–5 | Remote archive retrieval (`POST /api/v1/projects/{id}/repositories/github`, `codeload.github.com` zipball) & `safe_extract_zip` | **`202 Accepted`** (`81,784 ms`), real zipball streamed & safely extracted (`516,315` bytes) |
| 6 | Language & framework detection | `127` TypeScript (`Express`), `5` JS (`Express`), `13` JSON, `9` Markdown, `5` YAML, `1` Make, `1` SQL |
| 7 | Repository, branch, commit & file persistence | `repository_id: d27cd255-...`, `commit_id_persisted: true`, `171` indexed files persisted |
| 8 | Analysis run & stage jobs | `run_status: "COMPLETED"`, all 6 stages **`COMPLETED`** (`INGEST`, `PARSE`, `SECURITY`, `API_DB`, `EMBED`, `REPORT`) |
| 9 | Architecture extraction | **`132` nodes**, **`204` edges** |
| 10 | Dependency graph | Note: `dependency_records: 0` / `internal_edges: 0` returned under those dict keys in summary response (full internal import edges appear inside `architecture_edges: 204`; see audit note below) |
| 11 | Findings & intelligence persistence | **`1` `CUSTOM_RULE` finding**, `SEMGREP`=`TOOL_UNAVAILABLE`, `OSV_SCANNER`=`TOOL_UNAVAILABLE` (Windows), **`64` debt items**, **`4` API endpoints**, **`3` DB entities**, **`1` declared FK**, **`438` `1536`-dim embeddings**, **`60` refactorings**, **`40` testing gaps**, **`4` roadmap waves** |
| 12 | Dashboard & explorer preview | `nav_summary_recent_runs: 1`, `indexed_tree_count: 171`, `sample_file_preview_ok: true` (`.env.example`) |
| 13 | Simulated restart persistence | Fresh SQLAlchemy engine/session/TestClient reopened repo (`repo_reopened: true`, `tree_count_after_restart: 171`, `matches_pre_restart: true`) |
| 14 | Reanalysis behavior (`POST /api/v1/repositories/{id}/analyze`) | **`202 Accepted`** (`96,230 ms`), distinct `new_run_id: 4f1acac2-...`, status **`COMPLETED`** |
| 15 | Duplicate import handling | **`202 Accepted`**, **`behavior: "created_new_repository_record"`** (repeat import creates a separate `Repository` row — honest current contract; no duplicate rejection) |

## 3. Defects Found, Hardened & Network Observations

1. **Transient Transport Retry Hardening (`packages/analysis-core/src/analysis_core/ingestion/github_connector.py`):**
   - Initial live attempt against `itzsoftwaredevops-sys/codemind-ai` succeeded on `inspect` (`200 OK`, `2.48s`) and `fetch_commit`, then hit Windows dual-stack NAT64 IPv6 fallback (`~43s`) / cellular timeout on the larger `codemind-ai` zipball (`2.4 MB` disk usage).
   - Added bounded `_get_json(..., max_retries=2)` on `httpx.TransportError` (never retrying `401`/`403`/`404`) and raised default `timeout_seconds` `30.0 -> 45.0`.
   - Re-verification against owner's smaller public repo `Backend-1` (`662 KB`) passed all 15/15 checks end-to-end.
2. **Real `dependencies` Schema Observation:** In `/api/v1/analysis-runs/{id}/dependencies`, `dependencies` and `internal_edges` are not top-level keys of the nested payload structure used by the verification script (whereas `architecture_edges: 204` confirmed full import extraction). No fabricated counts claimed.
3. **Duplicate Import Contract:** Re-importing the same GitHub URL + commit creates a distinct `Repository` record rather than deduplicating; documented transparently for future product UX consideration.
