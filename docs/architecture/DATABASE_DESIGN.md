# Database Design — CODEMIND AI

**Engine:** PostgreSQL 16+ with `pgvector` extension  
**ORM / Migrations:** SQLAlchemy 2.x + Alembic (introduced in Phase 1)  
**Primary Keys:** UUIDv4 / UUIDv7 across all core entities  
**Tenant Isolation:** Every project, repository, analysis, finding, and AI record carries or joins strictly to `workspace_id`.

---

## 1. Entity Groups (30 Core Entities)

### A. Identity, Auth & Tenancy
1. `users` (`id`, `email` UNIQUE, `password_hash`, `full_name`, `is_verified`, `is_active`, `global_role`, `created_at`, `updated_at`)
2. `sessions` (`id`, `user_id` FK, `token_hash` UNIQUE, `ip_address`, `user_agent`, `expires_at`, `revoked_at`, `created_at`)
3. `workspaces` (`id`, `name`, `slug` UNIQUE, `owner_id` FK, `ai_sharing_enabled`, `created_at`, `updated_at`)
4. `workspace_members` (`id`, `workspace_id` FK, `user_id` FK, `role` [`WORKSPACE_OWNER`|`ADMIN`|`DEVELOPER`|`VIEWER`], `invited_by`, `created_at`; UNIQUE `(workspace_id, user_id)`)

### B. Projects & Repositories
5. `projects` (`id`, `workspace_id` FK, `name`, `slug`, `description`, `status` [`ACTIVE`|`ARCHIVED`], `created_by` FK, `created_at`, `updated_at`; UNIQUE `(workspace_id, slug)`)
6. `repositories` (`id`, `project_id` FK, `source_type` [`ZIP`|`GITHUB`], `name`, `remote_url`, `default_branch`, `visibility`, `storage_ref`, `created_at`, `updated_at`)
7. `repository_branches` (`id`, `repository_id` FK, `name`, `is_default`, `head_commit_sha`, `updated_at`; UNIQUE `(repository_id, name)`)
8. `repository_commits` (`id`, `repository_id` FK, `branch_id` FK nullable, `commit_sha`, `author_name`, `message`, `committed_at`, `created_at`; UNIQUE `(repository_id, commit_sha)`)
9. `repository_files` (`id`, `repository_id` FK, `commit_id` FK nullable, `analysis_run_id` FK, `path`, `extension`, `language`, `size_bytes`, `line_count`, `sha256`, `is_binary`, `is_ignored`)

### C. Analysis Orchestration
10. `analysis_runs` (`id`, `workspace_id` FK, `project_id` FK, `repository_id` FK, `commit_id` FK nullable, `triggered_by` FK, `status` [`QUEUED`|`RUNNING`|`PARTIAL`|`COMPLETED`|`FAILED`|`CANCELLED`], `coverage_summary` JSONB, `started_at`, `completed_at`, `created_at`)
11. `analysis_jobs` (`id`, `analysis_run_id` FK, `celery_task_id`, `stage` [`INGEST`|`PARSE`|`SECURITY`|`API_DB`|`EMBED`|`REPORT`], `status`, `progress_pct`, `attempts`, `error_message`, `started_at`, `completed_at`)
12. `detected_languages` (`id`, `analysis_run_id` FK, `language`, `support_tier` [`FULL`|`PARTIAL`|`DETECTED_ONLY`|`UNSUPPORTED`], `file_count`, `line_count`, `byte_count`, `frameworks` JSONB)

### D. Architecture, Dependencies & Quality
13. `architecture_nodes` (`id`, `analysis_run_id` FK, `file_id` FK nullable, `node_type` [`MODULE`|`SERVICE`|`CONTROLLER`|`MODEL`|`ROUTE`|`COMPONENT`|`ENTRYPOINT`], `name`, `qualified_name`, `layer`, `evidence_source` [`AST`|`CONFIG`|`AI_INFERRED`], `metadata` JSONB)
14. `architecture_edges` (`id`, `analysis_run_id` FK, `source_node_id` FK, `target_node_id` FK, `edge_type` [`IMPORTS`|`CALLS`|`INHERITS`|`EXPOSES`|`USES_MODEL`], `evidence_file`, `evidence_line`, `is_inferred`, `confidence`)
15. `dependencies` (`id`, `analysis_run_id` FK, `ecosystem`, `name`, `version_spec`, `resolved_version`, `dependency_type` [`DIRECT`|`TRANSITIVE`|`DEV`], `manifest_path`, `is_outdated`, `is_unused_candidate`)
16. `quality_metrics` (`id`, `analysis_run_id` FK, `file_id` FK nullable, `scope` [`REPO`|`MODULE`|`FILE`|`FUNCTION`], `symbol_name`, `loc`, `cyclomatic_complexity`, `max_nesting`, `duplication_pct`, `maintainability_score`, `metric_kind` [`MEASURED`|`HEURISTIC`], `details` JSONB)

### E. Security & Technical Debt
17. `security_findings` (`id`, `analysis_run_id` FK, `rule_id`, `title`, `severity` [`CRITICAL`|`HIGH`|`MEDIUM`|`LOW`|`INFORMATIONAL`], `confidence` [`HIGH`|`MEDIUM`|`LOW`], `category`, `file_path`, `start_line`, `end_line`, `evidence_snippet_redacted`, `detection_source` [`SEMGREP`|`OSV_SCANNER`|`CUSTOM_RULE`], `explanation`, `remediation`, `verification_status` [`OPEN`|`FALSE_POSITIVE`|`DISMISSED`|`RESOLVED`], `reviewed_by` FK nullable, `fingerprint`)
18. `technical_debt_items` (`id`, `analysis_run_id` FK, `category`, `title`, `priority_score`, `risk_level`, `file_path`, `evidence_ref`, `remediation_summary`, `estimated_effort_min_hrs`, `estimated_effort_max_hrs`, `is_estimate` BOOLEAN DEFAULT TRUE)

### F. API & Database Intelligence
19. `api_endpoints` (`id`, `analysis_run_id` FK, `http_method`, `route_path`, `handler_name`, `file_path`, `line_number`, `request_schema` JSONB, `response_schema` JSONB, `auth_detected`, `confidence`, `extraction_source`)
20. `database_entities` (`id`, `analysis_run_id` FK, `table_name`, `orm_source` [`PRISMA`|`SQLALCHEMY`|`SQL_DDL`], `file_path`, `fields` JSONB, `indexes` JSONB)
21. `database_relationships` (`id`, `analysis_run_id` FK, `source_entity_id` FK, `target_entity_id` FK, `relationship_type` [`ONE_TO_ONE`|`ONE_TO_MANY`|`MANY_TO_MANY`], `is_declared` BOOLEAN, `evidence_detail`)
22. `documentation_records` (`id`, `analysis_run_id` FK, `doc_type` [`OPENAPI`|`MARKDOWN_API`|`ONBOARDING`], `content`, `created_at`)

### G. AI Intelligence, Recommendations & Reports
23. `ai_conversations` (`id`, `workspace_id` FK, `project_id` FK, `analysis_run_id` FK nullable, `user_id` FK, `title`, `created_at`, `updated_at`)
24. `ai_messages` (`id`, `conversation_id` FK, `role` [`USER`|`ASSISTANT`|`SYSTEM`], `content`, `citations` JSONB, `provider`, `model`, `prompt_tokens`, `completion_tokens`, `created_at`)
25. `code_embeddings` (`id`, `workspace_id` FK, `analysis_run_id` FK, `file_path`, `start_line`, `end_line`, `symbol_name`, `chunk_text_hash`, `embedding` VECTOR(1536), `metadata` JSONB)
26. `refactoring_recommendations` (`id`, `analysis_run_id` FK, `title`, `category`, `file_path`, `start_line`, `end_line`, `problem_statement`, `evidence`, `proposed_change`, `expected_benefit`, `risks`, `is_ai_generated`)
27. `test_recommendations` (`id`, `analysis_run_id` FK, `target_file`, `target_symbol`, `reason`, `suggested_cases` JSONB, `scaffold_code`, `is_ai_generated`)
28. `reports` (`id`, `workspace_id` FK, `analysis_run_id` FK, `generated_by` FK, `format` [`WEB`|`MARKDOWN`|`PDF`], `storage_ref`, `summary_json` JSONB, `created_at`)

### H. Governance & Configuration
29. `audit_logs` (`id`, `workspace_id` FK nullable, `actor_user_id` FK nullable, `action`, `resource_type`, `resource_id`, `ip_address`, `metadata` JSONB, `created_at`)
30. `provider_configurations` (`id`, `workspace_id` FK nullable, `provider` [`GEMINI`|`CLAUDE`|`OPENAI`], `model_name`, `encrypted_api_key`, `is_enabled`, `allow_code_egress`, `created_by` FK, `updated_at`)

---

## 2. Core Relationships Diagram

```mermaid
erDiagram
    workspaces ||--o{ workspace_members : has
    users ||--o{ workspace_members : joins
    workspaces ||--o{ projects : owns
    projects ||--o{ repositories : contains
    repositories ||--o{ repository_branches : tracks
    repositories ||--o{ repository_commits : records
    repositories ||--o{ analysis_runs : triggers
    analysis_runs ||--o{ analysis_jobs : schedules
    analysis_runs ||--o{ repository_files : indexes
    analysis_runs ||--o{ detected_languages : summarizes
    analysis_runs ||--o{ architecture_nodes : extracts
    analysis_runs ||--o{ architecture_edges : links
    analysis_runs ||--o{ dependencies : inventories
    analysis_runs ||--o{ quality_metrics : measures
    analysis_runs ||--o{ security_findings : flags
    analysis_runs ||--o{ technical_debt_items : estimates
    analysis_runs ||--o{ api_endpoints : discovers
    analysis_runs ||--o{ database_entities : parses
    database_entities ||--o{ database_relationships : relates
    analysis_runs ||--o{ code_embeddings : indexes
    projects ||--o{ ai_conversations : hosts
    ai_conversations ||--o{ ai_messages : stores
    analysis_runs ||--o{ reports : generates
```

## 3. Storage Policy

- Raw repository archives and extracted snapshots live in isolated filesystem/object storage (`STORAGE_ROOT`), **not** as large BLOBs in PostgreSQL.
- `repository_files` stores metadata, path, language, line count, and SHA-256 hash.
- CASCADE deletes apply cleanly from `projects` -> `repositories` -> `analysis_runs` -> derived analysis tables, while `audit_logs` retain immutable actor references (`ON DELETE SET NULL`).
