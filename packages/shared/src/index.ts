import { z } from "zod";

export const WorkspaceRoleSchema = z.enum([
  "WORKSPACE_OWNER",
  "ADMIN",
  "DEVELOPER",
  "VIEWER",
]);
export type WorkspaceRole = z.infer<typeof WorkspaceRoleSchema>;

export const ProjectStatusSchema = z.enum(["ACTIVE", "ARCHIVED"]);
export type ProjectStatus = z.infer<typeof ProjectStatusSchema>;

export const UserSchema = z.object({
  id: z.string().uuid(),
  email: z.string().email(),
  full_name: z.string(),
  is_verified: z.boolean(),
  is_active: z.boolean(),
  global_role: z.string(),
  created_at: z.string(),
});
export type User = z.infer<typeof UserSchema>;

export const AuthSessionDataSchema = z.object({
  access_token: z.string(),
  token_type: z.string(),
  expires_in: z.number(),
  user: UserSchema,
  dev_verification_token: z.string().nullable().optional(),
});
export type AuthSessionData = z.infer<typeof AuthSessionDataSchema>;

export const WorkspaceSchema = z.object({
  id: z.string().uuid(),
  name: z.string(),
  slug: z.string(),
  description: z.string().nullable(),
  owner_id: z.string().uuid(),
  ai_sharing_enabled: z.boolean(),
  role: z.string(),
  project_count: z.number(),
  member_count: z.number(),
  created_at: z.string(),
  updated_at: z.string(),
});
export type Workspace = z.infer<typeof WorkspaceSchema>;

export const WorkspaceMemberSchema = z.object({
  id: z.string().uuid(),
  user_id: z.string().uuid(),
  email: z.string().email(),
  full_name: z.string(),
  role: z.string(),
  created_at: z.string(),
});
export type WorkspaceMember = z.infer<typeof WorkspaceMemberSchema>;

export const ProjectSchema = z.object({
  id: z.string().uuid(),
  workspace_id: z.string().uuid(),
  name: z.string(),
  slug: z.string(),
  description: z.string().nullable(),
  status: ProjectStatusSchema,
  created_by: z.string().uuid().nullable(),
  created_at: z.string(),
  updated_at: z.string(),
});
export type Project = z.infer<typeof ProjectSchema>;

export const AuditEventSchema = z.object({
  id: z.string().uuid(),
  workspace_id: z.string().uuid().nullable(),
  actor_user_id: z.string().uuid().nullable(),
  action: z.string(),
  resource_type: z.string(),
  resource_id: z.string().nullable(),
  details: z.record(z.string(), z.unknown()),
  created_at: z.string(),
});
export type AuditEvent = z.infer<typeof AuditEventSchema>;

export const RepositorySchema = z.object({
  id: z.string().uuid(),
  workspace_id: z.string().uuid(),
  project_id: z.string().uuid(),
  source_type: z.enum(["ZIP", "GITHUB"]),
  name: z.string(),
  remote_url: z.string().nullable(),
  default_branch: z.string(),
  visibility: z.string(),
  created_at: z.string(),
  updated_at: z.string(),
});
export type Repository = z.infer<typeof RepositorySchema>;

export const AnalysisJobSchema = z.object({
  id: z.string().uuid(),
  stage: z.string(),
  status: z.string(),
  progress_pct: z.number(),
  attempts: z.number(),
  error_message: z.string().nullable(),
  started_at: z.string().nullable(),
  completed_at: z.string().nullable(),
});
export type AnalysisJob = z.infer<typeof AnalysisJobSchema>;

export const DetectedLanguageSchema = z.object({
  id: z.string().uuid(),
  language: z.string(),
  support_tier: z.string(),
  file_count: z.number(),
  line_count: z.number(),
  byte_count: z.number(),
  frameworks: z.array(z.string()),
});
export type DetectedLanguage = z.infer<typeof DetectedLanguageSchema>;

export const AnalysisRunSchema = z.object({
  id: z.string().uuid(),
  workspace_id: z.string().uuid(),
  project_id: z.string().uuid(),
  repository_id: z.string().uuid(),
  commit_id: z.string().uuid().nullable(),
  status: z.string(),
  coverage_summary: z.record(z.string(), z.unknown()),
  error_message: z.string().nullable(),
  started_at: z.string().nullable(),
  completed_at: z.string().nullable(),
  created_at: z.string(),
  jobs: z.array(AnalysisJobSchema),
  detected_languages: z.array(DetectedLanguageSchema),
});
export type AnalysisRun = z.infer<typeof AnalysisRunSchema>;

export const RepositoryFileSchema = z.object({
  id: z.string().uuid(),
  repository_id: z.string().uuid(),
  analysis_run_id: z.string().uuid(),
  path: z.string(),
  extension: z.string(),
  language: z.string().nullable(),
  support_tier: z.string(),
  size_bytes: z.number(),
  line_count: z.number(),
  sha256: z.string(),
  is_binary: z.boolean(),
  is_ignored: z.boolean(),
  is_manifest: z.boolean(),
});
export type RepositoryFile = z.infer<typeof RepositoryFileSchema>;

export const RepositoryFileContentSchema = z.object({
  file: RepositoryFileSchema,
  content: z.string(),
  truncated: z.boolean(),
});
export type RepositoryFileContent = z.infer<typeof RepositoryFileContentSchema>;

export const GitHubInspectSchema = z.object({
  owner: z.string(),
  repo: z.string(),
  full_name: z.string(),
  default_branch: z.string(),
  is_private: z.boolean(),
  html_url: z.string(),
  description: z.string().nullable(),
  branches: z.array(z.object({ name: z.string(), commit_sha: z.string() })),
});
export type GitHubInspect = z.infer<typeof GitHubInspectSchema>;

export const DependencyRecordSchema = z.object({
  id: z.string().uuid(),
  ecosystem: z.string(),
  name: z.string(),
  version_spec: z.string(),
  resolved_version: z.string().nullable(),
  dependency_type: z.string(),
  manifest_path: z.string(),
  is_outdated: z.boolean(),
  is_unused_candidate: z.boolean(),
});
export type DependencyRecord = z.infer<typeof DependencyRecordSchema>;

export const ArchitectureNodeSchema = z.object({
  id: z.string().uuid(),
  file_id: z.string().uuid().nullable(),
  node_type: z.string(),
  name: z.string(),
  qualified_name: z.string(),
  layer: z.string(),
  evidence_source: z.string(),
  node_metadata: z.record(z.string(), z.unknown()),
});
export type ArchitectureNode = z.infer<typeof ArchitectureNodeSchema>;

export const ArchitectureEdgeSchema = z.object({
  id: z.string().uuid(),
  source_node_id: z.string().uuid(),
  target_node_id: z.string().uuid(),
  edge_type: z.string(),
  evidence_file: z.string(),
  evidence_line: z.number(),
  is_inferred: z.boolean(),
  confidence: z.number(),
});
export type ArchitectureEdge = z.infer<typeof ArchitectureEdgeSchema>;

export const CouplingHotspotSchema = z.object({
  file_path: z.string(),
  fan_in: z.number(),
  fan_out: z.number(),
  instability: z.number(),
});
export type CouplingHotspot = z.infer<typeof CouplingHotspotSchema>;

export const DependenciesPayloadSchema = z.object({
  analysis_run_id: z.string().uuid(),
  declared_dependencies: z.array(DependencyRecordSchema),
  nodes: z.array(ArchitectureNodeSchema),
  edges: z.array(ArchitectureEdgeSchema),
  circular_dependencies: z.array(z.array(z.string())),
  max_dependency_depth: z.number(),
  coupling_hotspots: z.array(CouplingHotspotSchema),
});
export type DependenciesPayload = z.infer<typeof DependenciesPayloadSchema>;

export const QualityMetricSchema = z.object({
  id: z.string().uuid(),
  file_id: z.string().uuid().nullable(),
  scope: z.string(),
  symbol_name: z.string().nullable(),
  loc: z.number(),
  cyclomatic_complexity: z.number(),
  max_nesting: z.number(),
  duplication_pct: z.number(),
  maintainability_score: z.number(),
  metric_kind: z.string(),
  details: z.record(z.string(), z.unknown()),
});
export type QualityMetric = z.infer<typeof QualityMetricSchema>;

export const QualityPayloadSchema = z.object({
  analysis_run_id: z.string().uuid(),
  summary: z.record(z.string(), z.unknown()),
  repo_metric: QualityMetricSchema.nullable(),
  file_metrics: z.array(QualityMetricSchema),
  function_hotspots: z.array(QualityMetricSchema),
  duplication_blocks: z.array(z.record(z.string(), z.unknown())),
});
export type QualityPayload = z.infer<typeof QualityPayloadSchema>;

export const VerificationStatusSchema = z.enum([
  "OPEN",
  "FALSE_POSITIVE",
  "DISMISSED",
  "RESOLVED",
]);
export type VerificationStatus = z.infer<typeof VerificationStatusSchema>;

export const ScannerCoverageSchema = z.object({
  scanner: z.string(),
  available: z.boolean(),
  status: z.string(),
  findings_count: z.number(),
  detail: z.string(),
});
export type ScannerCoverage = z.infer<typeof ScannerCoverageSchema>;

export const SecurityFindingSchema = z.object({
  id: z.string().uuid(),
  analysis_run_id: z.string().uuid(),
  rule_id: z.string(),
  title: z.string(),
  severity: z.string(),
  confidence: z.string(),
  category: z.string(),
  file_path: z.string(),
  start_line: z.number(),
  end_line: z.number(),
  evidence_snippet_redacted: z.string(),
  detection_source: z.string(),
  explanation: z.string(),
  remediation: z.string(),
  verification_status: VerificationStatusSchema,
  reviewed_by: z.string().uuid().nullable(),
  fingerprint: z.string(),
  created_at: z.string(),
});
export type SecurityFinding = z.infer<typeof SecurityFindingSchema>;

export const SecurityPayloadSchema = z.object({
  analysis_run_id: z.string().uuid(),
  scanners: z.array(ScannerCoverageSchema),
  severity_counts: z.record(z.string(), z.number()),
  findings: z.array(SecurityFindingSchema),
});
export type SecurityPayload = z.infer<typeof SecurityPayloadSchema>;

export const TechnicalDebtItemSchema = z.object({
  id: z.string().uuid(),
  analysis_run_id: z.string().uuid(),
  category: z.string(),
  title: z.string(),
  priority_score: z.number(),
  risk_level: z.string(),
  file_path: z.string().nullable(),
  evidence_ref: z.string(),
  remediation_summary: z.string(),
  estimated_effort_min_hrs: z.number(),
  estimated_effort_max_hrs: z.number(),
  is_estimate: z.boolean(),
});
export type TechnicalDebtItem = z.infer<typeof TechnicalDebtItemSchema>;

export const TechnicalDebtPayloadSchema = z.object({
  analysis_run_id: z.string().uuid(),
  total_estimated_min_hrs: z.number(),
  total_estimated_max_hrs: z.number(),
  items: z.array(TechnicalDebtItemSchema),
});
export type TechnicalDebtPayload = z.infer<typeof TechnicalDebtPayloadSchema>;

export const ArchitecturePayloadSchema = z.object({
  analysis_run_id: z.string().uuid(),
  layer_counts: z.record(z.string(), z.number()),
  node_type_counts: z.record(z.string(), z.number()),
  nodes: z.array(ArchitectureNodeSchema),
  edges: z.array(ArchitectureEdgeSchema),
});
export type ArchitecturePayload = z.infer<typeof ArchitecturePayloadSchema>;

export const ApiEndpointSchema = z.object({
  id: z.string().uuid(),
  http_method: z.string(),
  route_path: z.string(),
  handler_name: z.string(),
  file_path: z.string(),
  line_number: z.number(),
  request_schema: z.record(z.string(), z.unknown()),
  response_schema: z.record(z.string(), z.unknown()),
  auth_detected: z.boolean(),
  confidence: z.number(),
  extraction_source: z.string(),
});
export type ApiEndpoint = z.infer<typeof ApiEndpointSchema>;

export const ApiEndpointsPayloadSchema = z.object({
  analysis_run_id: z.string().uuid(),
  endpoints: z.array(ApiEndpointSchema),
  openapi_spec: z.record(z.string(), z.unknown()).nullable().optional(),
  markdown_docs: z.string().nullable().optional(),
});
export type ApiEndpointsPayload = z.infer<typeof ApiEndpointsPayloadSchema>;

export const DatabaseFieldSchema = z.object({
  name: z.string(),
  field_type: z.string(),
  primary_key: z.boolean().optional(),
  nullable: z.boolean().optional(),
  unique: z.boolean().optional(),
  indexed: z.boolean().optional(),
  foreign_key_target: z.string().nullable().optional(),
});
export type DatabaseField = z.infer<typeof DatabaseFieldSchema>;

export const DatabaseEntitySchema = z.object({
  id: z.string().uuid(),
  table_name: z.string(),
  orm_source: z.string(),
  file_path: z.string(),
  fields: z.array(DatabaseFieldSchema),
  indexes: z.array(z.string()),
});
export type DatabaseEntity = z.infer<typeof DatabaseEntitySchema>;

export const DatabaseRelationshipSchema = z.object({
  id: z.string().uuid(),
  source_entity_id: z.string().uuid(),
  target_entity_id: z.string().uuid(),
  relationship_type: z.string(),
  is_declared: z.boolean(),
  evidence_detail: z.string(),
});
export type DatabaseRelationship = z.infer<typeof DatabaseRelationshipSchema>;

export const DatabaseSchemaPayloadSchema = z.object({
  analysis_run_id: z.string().uuid(),
  entities: z.array(DatabaseEntitySchema),
  relationships: z.array(DatabaseRelationshipSchema),
  declared_count: z.number(),
  inferred_count: z.number(),
});
export type DatabaseSchemaPayload = z.infer<typeof DatabaseSchemaPayloadSchema>;

export const SupportedAiProviderSchema = z.enum(["GEMINI", "CLAUDE", "OPENAI"]);
export type SupportedAiProvider = z.infer<typeof SupportedAiProviderSchema>;

export const AiConfigSchema = z.object({
  workspace_id: z.string().uuid(),
  allow_code_egress: z.boolean(),
  provider: SupportedAiProviderSchema,
  model_name: z.string(),
  is_enabled: z.boolean(),
  has_api_key: z.boolean(),
  key_hint: z.string().nullable().optional(),
  updated_at: z.string().nullable().optional(),
});
export type AiConfig = z.infer<typeof AiConfigSchema>;

export const AiCitationSchema = z.object({
  file_path: z.string(),
  start_line: z.number(),
  end_line: z.number(),
  symbol_name: z.string().nullable().optional(),
  excerpt: z.string().default(""),
});
export type AiCitation = z.infer<typeof AiCitationSchema>;

export const AiConversationSchema = z.object({
  id: z.string().uuid(),
  workspace_id: z.string().uuid(),
  project_id: z.string().uuid(),
  analysis_run_id: z.string().uuid().nullable().optional(),
  user_id: z.string().uuid().nullable().optional(),
  title: z.string(),
  message_count: z.number(),
  created_at: z.string(),
  updated_at: z.string(),
});
export type AiConversation = z.infer<typeof AiConversationSchema>;

export const AiMessageSchema = z.object({
  id: z.string().uuid(),
  conversation_id: z.string().uuid(),
  role: z.string(),
  content: z.string(),
  citations: z.array(AiCitationSchema),
  provider: z.string(),
  model: z.string(),
  prompt_tokens: z.number(),
  completion_tokens: z.number(),
  created_at: z.string(),
});
export type AiMessage = z.infer<typeof AiMessageSchema>;

export const AiConversationDetailSchema = z.object({
  conversation: AiConversationSchema,
  messages: z.array(AiMessageSchema),
  ai_config: AiConfigSchema,
});
export type AiConversationDetail = z.infer<typeof AiConversationDetailSchema>;

export const AiMessageExchangeSchema = z.object({
  user_message: AiMessageSchema,
  assistant_message: AiMessageSchema,
  mode: z.string(),
  egress_used: z.boolean(),
});
export type AiMessageExchange = z.infer<typeof AiMessageExchangeSchema>;

export const RefactoringRecommendationSchema = z.object({
  id: z.string().uuid(),
  title: z.string(),
  category: z.string(),
  file_path: z.string(),
  start_line: z.number(),
  end_line: z.number(),
  problem_statement: z.string(),
  evidence: z.string(),
  proposed_change: z.string(),
  expected_benefit: z.string(),
  risks: z.string(),
  priority_score: z.number(),
  is_ai_generated: z.boolean(),
});
export type RefactoringRecommendation = z.infer<typeof RefactoringRecommendationSchema>;

export const RefactoringRecommendationsPayloadSchema = z.object({
  analysis_run_id: z.string().uuid(),
  items: z.array(RefactoringRecommendationSchema),
  category_counts: z.record(z.string(), z.number()),
  total: z.number(),
});
export type RefactoringRecommendationsPayload = z.infer<
  typeof RefactoringRecommendationsPayloadSchema
>;

export const TestRecommendationSchema = z.object({
  id: z.string().uuid(),
  target_file: z.string(),
  target_symbol: z.string().nullable().optional(),
  reason: z.string(),
  suggested_cases: z.array(z.string()),
  scaffold_code: z.string(),
  priority_score: z.number(),
  is_ai_generated: z.boolean(),
});
export type TestRecommendation = z.infer<typeof TestRecommendationSchema>;

export const TestRecommendationsPayloadSchema = z.object({
  analysis_run_id: z.string().uuid(),
  items: z.array(TestRecommendationSchema),
  total: z.number(),
});
export type TestRecommendationsPayload = z.infer<typeof TestRecommendationsPayloadSchema>;

export const ImpactEdgeRefSchema = z.object({
  source_file: z.string(),
  target_file: z.string(),
  edge_type: z.string(),
  evidence_line: z.number(),
  is_inferred: z.boolean(),
});
export type ImpactEdgeRef = z.infer<typeof ImpactEdgeRefSchema>;

export const ChangeImpactSchema = z.object({
  analysis_run_id: z.string().uuid(),
  target_file: z.string(),
  target_symbol: z.string().nullable().optional(),
  direct_dependents: z.array(z.string()),
  transitive_dependents: z.array(z.string()),
  direct_dependencies: z.array(z.string()),
  impact_edges: z.array(ImpactEdgeRefSchema),
  impacted_endpoints: z.array(z.record(z.string(), z.unknown())),
  related_security_findings: z.array(z.record(z.string(), z.unknown())),
  recommended_test_targets: z.array(z.string()),
  impact_score: z.number(),
  risk_level: z.string(),
  analysis_basis: z.string(),
  summary: z.string(),
});
export type ChangeImpact = z.infer<typeof ChangeImpactSchema>;

export const RoadmapStepItemSchema = z.object({
  item_type: z.string(),
  title: z.string(),
  file_path: z.string().nullable().optional(),
  priority_score: z.number(),
  rationale: z.string(),
  estimated_min_hrs: z.number(),
  estimated_max_hrs: z.number(),
  is_estimate: z.boolean(),
});
export type RoadmapStepItem = z.infer<typeof RoadmapStepItemSchema>;

export const ModernizationWaveSchema = z.object({
  wave_number: z.number(),
  name: z.string(),
  objective: z.string(),
  priority: z.string(),
  estimated_min_hrs: z.number(),
  estimated_max_hrs: z.number(),
  items: z.array(RoadmapStepItemSchema),
});
export type ModernizationWave = z.infer<typeof ModernizationWaveSchema>;

export const ModernizationRoadmapSchema = z.object({
  analysis_run_id: z.string().uuid(),
  project_name: z.string(),
  summary: z.string(),
  total_estimated_min_hrs: z.number(),
  total_estimated_max_hrs: z.number(),
  is_estimate: z.boolean(),
  waves: z.array(ModernizationWaveSchema),
  markdown: z.string(),
});
export type ModernizationRoadmap = z.infer<typeof ModernizationRoadmapSchema>;

export const ReportSectionSchema = z.object({
  number: z.number(),
  title: z.string(),
  classification: z.string(),
  summary: z.string(),
  highlights: z.array(z.string()),
  metrics: z.record(z.string(), z.unknown()).default({}),
});
export type ReportSection = z.infer<typeof ReportSectionSchema>;

export const ReportSummarySchema = z.object({
  id: z.string().uuid(),
  workspace_id: z.string().uuid(),
  analysis_run_id: z.string().uuid(),
  generated_by: z.string().uuid().nullable().optional(),
  format: z.string(),
  storage_ref: z.string().nullable().optional(),
  health_verdict: z.string(),
  sections_count: z.number(),
  created_at: z.string(),
});
export type ReportSummary = z.infer<typeof ReportSummarySchema>;

export const ReportDetailSchema = ReportSummarySchema.extend({
  summary_json: z.object({
    title: z.string().optional(),
    project_name: z.string().optional(),
    repository_name: z.string().optional(),
    analysis_run_id: z.string().optional(),
    generated_at: z.string().optional(),
    health_verdict: z.string().optional(),
    sections: z.array(ReportSectionSchema).default([]),
  }),
});
export type ReportDetail = z.infer<typeof ReportDetailSchema>;

export const SnapshotCompareSchema = z.object({
  base_run_id: z.string(),
  target_run_id: z.string(),
  verdict: z.string(),
  files_delta: z.object({
    added: z.array(z.string()),
    removed: z.array(z.string()),
    modified: z.array(z.string()),
    added_count: z.number(),
    removed_count: z.number(),
    modified_count: z.number(),
  }),
  metrics_delta: z.object({
    loc_delta: z.number(),
    avg_complexity_delta: z.number(),
    maintainability_delta: z.number(),
    duplication_pct_delta: z.number(),
    circular_dependencies_delta: z.number(),
    api_endpoints_delta: z.number(),
    database_entities_delta: z.number(),
  }),
  security_delta: z.object({
    new_findings_count: z.number(),
    resolved_findings_count: z.number(),
    unchanged_findings_count: z.number(),
    unassessed_findings_count: z.number().default(0),
    uncomparable_scanners: z.array(z.string()).default([]),
    new_findings: z.array(z.record(z.string(), z.unknown())),
    resolved_findings: z.array(z.record(z.string(), z.unknown())),
    unassessed_findings: z.array(z.record(z.string(), z.unknown())).default([]),
  }),
  dependencies_delta: z.object({
    added: z.array(z.string()),
    removed: z.array(z.string()),
  }),
});
export type SnapshotCompare = z.infer<typeof SnapshotCompareSchema>;

export const NavLanguageSummarySchema = z.object({
  language: z.string(),
  support_tier: z.string(),
  file_count: z.number(),
});

export const NavProjectSummarySchema = z.object({
  id: z.string().uuid(),
  workspace_id: z.string().uuid(),
  workspace_name: z.string(),
  name: z.string(),
  slug: z.string(),
  description: z.string().nullable().optional(),
  status: z.string(),
  repository_count: z.number(),
  completed_runs_count: z.number(),
  latest_run_id: z.string().uuid().nullable().optional(),
  latest_run_status: z.string().nullable().optional(),
  latest_run_at: z.string().nullable().optional(),
});
export type NavProjectSummary = z.infer<typeof NavProjectSummarySchema>;

export const NavRunSummarySchema = z.object({
  id: z.string().uuid(),
  project_id: z.string().uuid(),
  project_name: z.string(),
  workspace_id: z.string().uuid(),
  workspace_name: z.string(),
  repository_id: z.string().uuid(),
  repository_name: z.string(),
  source_type: z.string(),
  default_branch: z.string(),
  status: z.string(),
  error_message: z.string().nullable().optional(),
  created_at: z.string(),
  completed_at: z.string().nullable().optional(),
  detected_languages: z.array(NavLanguageSummarySchema).default([]),
});
export type NavRunSummary = z.infer<typeof NavRunSummarySchema>;

export const NavigationSummarySchema = z.object({
  workspaces: z.array(WorkspaceSchema),
  recent_projects: z.array(NavProjectSummarySchema),
  recent_runs: z.array(NavRunSummarySchema),
});
export type NavigationSummary = z.infer<typeof NavigationSummarySchema>;

export const CapabilitiesSchema = z.object({
  ingestion_active: z.boolean(),
  analysis_engine_active: z.boolean(),
  invite_only_registration: z.boolean().default(false),
  planned_initial_languages: z.array(
    z.object({ language: z.string(), support_tier: z.string() })
  ),
  extensible_languages: z.array(z.string()),
});
export type Capabilities = z.infer<typeof CapabilitiesSchema>;

export const ReadinessSchema = z.object({
  service: z.string(),
  status: z.string(),
  checks: z.object({
    database: z.string(),
    redis: z.string(),
    storage: z.string(),
  }),
});
export type Readiness = z.infer<typeof ReadinessSchema>;

export const AdminJobSchema = z.object({
  id: z.string().uuid(),
  analysis_run_id: z.string().uuid(),
  stage: z.string(),
  status: z.string(),
  progress_pct: z.number(),
  attempts: z.number(),
  error_message: z.string().nullable().optional(),
  started_at: z.string().nullable().optional(),
  completed_at: z.string().nullable().optional(),
});
export type AdminJob = z.infer<typeof AdminJobSchema>;

export const LoginInputSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(1, "Password is required"),
});

export const RegisterInputSchema = z.object({
  full_name: z.string().min(2, "Full name must be at least 2 characters").max(120),
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(8, "Password must be at least 8 characters").max(128),
  invite_code: z.string().max(128).optional(),
});

export const WorkspaceCreateInputSchema = z.object({
  name: z.string().min(2, "Workspace name must be at least 2 characters").max(120),
  description: z.string().max(1000).optional(),
});

export const ProjectCreateInputSchema = z.object({
  name: z.string().min(2, "Project name must be at least 2 characters").max(120),
  description: z.string().max(1000).optional(),
});

const ROLE_ORDER: Record<string, number> = {
  VIEWER: 1,
  DEVELOPER: 2,
  ADMIN: 3,
  WORKSPACE_OWNER: 4,
  SUPER_ADMIN: 5,
};

export function hasMinWorkspaceRole(role: string, minRole: WorkspaceRole): boolean {
  return (ROLE_ORDER[role] ?? 0) >= (ROLE_ORDER[minRole] ?? 99);
}

export function formatRoleLabel(role: string): string {
  return role
    .split("_")
    .map((part) => part.charAt(0) + part.slice(1).toLowerCase())
    .join(" ");
}
