# REST API Specification — CODEMIND AI

**Base Path:** `/api/v1`  
**OpenAPI Documentation:** `/api/v1/openapi.json`, `/api/v1/docs` (FastAPI automatic schema)  
**Validation:** Pydantic v2 (backend), Zod (frontend)

---

## 1. Standard Response Envelopes

### Success Response
```json
{
  "success": true,
  "data": {},
  "meta": {
    "request_id": "uuid",
    "timestamp": "2026-12-02T22:00:00Z"
  }
}
```

### Error Response
```json
{
  "success": false,
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "Human-readable description",
    "details": {}
  },
  "meta": {
    "request_id": "uuid",
    "timestamp": "2026-12-02T22:00:00Z"
  }
}
```

## 2. Planned Endpoint Groups (By Phase)

### Health & Metadata (Phase 0–1)
- `GET /api/v1/health` — Service health, DB & Redis readiness status.
- `GET /api/v1/capabilities` — Supported languages and analysis support tiers.

### Identity & Auth (Phase 1)
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/logout`
- `POST /api/v1/auth/verify-email`
- `POST /api/v1/auth/password-reset/request`
- `POST /api/v1/auth/password-reset/confirm`
- `GET /api/v1/users/me`
- `PATCH /api/v1/users/me`

### Workspaces & Projects (Phase 1, extended in Phase 8)
- `GET /api/v1/workspaces` | `POST /api/v1/workspaces`
- `GET /api/v1/workspaces/{workspace_id}` | `PATCH /api/v1/workspaces/{workspace_id}`
- `GET /api/v1/workspaces/{workspace_id}/members` | `POST /api/v1/workspaces/{workspace_id}/members`
- `GET /api/v1/workspaces/{workspace_id}/projects` | `POST /api/v1/workspaces/{workspace_id}/projects`
- `GET /api/v1/projects/{project_id}` | `PATCH /api/v1/projects/{project_id}` | `DELETE /api/v1/projects/{project_id}`

### Repository Ingestion & Explorer (Phase 2)
- `POST /api/v1/projects/{project_id}/repositories/upload` (multipart ZIP)
- `POST /api/v1/projects/{project_id}/repositories/github`
- `GET /api/v1/repositories/{repo_id}`
- `GET /api/v1/repositories/{repo_id}/tree`
- `GET /api/v1/repositories/{repo_id}/files/{file_id}/content`
- `POST /api/v1/repositories/{repo_id}/analyze`
- `GET /api/v1/analysis-runs/{run_id}` (status, job stages, coverage)

### Static, Security, Architecture, API & DB Intelligence (Phase 3–5)
- `GET /api/v1/analysis-runs/{run_id}/overview`
- `GET /api/v1/analysis-runs/{run_id}/architecture` (nodes, edges, layers, evidence)
- `GET /api/v1/analysis-runs/{run_id}/dependencies` (packages, internal graph, cycles)
- `GET /api/v1/analysis-runs/{run_id}/quality` (metrics, complexity, duplication)
- `GET /api/v1/analysis-runs/{run_id}/security`
- `PATCH /api/v1/security-findings/{finding_id}` (status: `FALSE_POSITIVE` / `DISMISSED` / `OPEN`)
- `GET /api/v1/analysis-runs/{run_id}/technical-debt`
- `GET /api/v1/analysis-runs/{run_id}/api-endpoints` (plus `?format=openapi|markdown`)
- `GET /api/v1/analysis-runs/{run_id}/database-schema`

### AI Copilot, Recommendations, Impact & Reports (Phase 6–8)
- `GET /api/v1/projects/{project_id}/conversations` | `POST /api/v1/projects/{project_id}/conversations`
- `POST /api/v1/conversations/{conversation_id}/messages`
- `GET /api/v1/analysis-runs/{run_id}/recommendations/refactoring`
- `GET /api/v1/analysis-runs/{run_id}/recommendations/testing`
- `POST /api/v1/analysis-runs/{run_id}/change-impact`
- `POST /api/v1/analysis-runs/{run_id}/reports` | `GET /api/v1/reports/{report_id}/export`
- `GET /api/v1/projects/{project_id}/history/compare?base_run_id=...&target_run_id=...`
- `GET /api/v1/admin/audit-logs` | `GET /api/v1/admin/jobs` | `PUT /api/v1/workspaces/{workspace_id}/ai-config`
