import type {
  AdminJob,
  AiConfig,
  AiConversation,
  AiConversationDetail,
  AiMessageExchange,
  AnalysisRun,
  ApiEndpointsPayload,
  ArchitecturePayload,
  AuditEvent,
  AuthSessionData,
  Capabilities,
  ChangeImpact,
  DatabaseSchemaPayload,
  DependenciesPayload,
  GitHubInspect,
  ModernizationRoadmap,
  NavigationSummary,
  Project,
  ProjectStatus,
  QualityPayload,
  Readiness,
  RefactoringRecommendationsPayload,
  ReportDetail,
  ReportSummary,
  Repository,
  RepositoryFile,
  RepositoryFileContent,
  SecurityFinding,
  SecurityPayload,
  SnapshotCompare,
  SupportedAiProvider,
  TechnicalDebtPayload,
  TestRecommendationsPayload,
  User,
  VerificationStatus,
  Workspace,
  WorkspaceMember,
  WorkspaceRole,
} from "@codemind/shared";

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

export class ApiClientError extends Error {
  code: string;
  status: number;

  constructor(code: string, message: string, status: number) {
    super(message);
    this.name = "ApiClientError";
    this.code = code;
    this.status = status;
  }
}

let inMemoryAccessToken: string | null = null;

export function setAccessToken(token: string | null): void {
  inMemoryAccessToken = token;
}

function readCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie
    .split("; ")
    .find((row) => row.startsWith(`${name}=`));
  return match ? decodeURIComponent(match.split("=").slice(1).join("=")) : null;
}

interface Envelope<T> {
  success: boolean;
  data: T;
  error?: {
    code?: string;
    message?: string;
  };
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  allowRefresh = true
): Promise<T> {
  const method = (options.method ?? "GET").toUpperCase();
  const headers = new Headers(options.headers);
  const isFormData = typeof FormData !== "undefined" && options.body instanceof FormData;
  if (!headers.has("Content-Type") && options.body && !isFormData) {
    headers.set("Content-Type", "application/json");
  }
  if (inMemoryAccessToken && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${inMemoryAccessToken}`);
  }
  if (["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
    const csrf = readCookie("codemind_csrf_token");
    if (csrf) {
      headers.set("X-CSRF-Token", csrf);
    }
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    method,
    headers,
    credentials: "include",
  });

  if (
    res.status === 401 &&
    allowRefresh &&
    !path.startsWith("/auth/login") &&
    !path.startsWith("/auth/register") &&
    !path.startsWith("/auth/refresh")
  ) {
    const refreshed = await tryRefreshSession();
    if (refreshed) {
      return request<T>(path, options, false);
    }
  }

  const body = (await res.json().catch(() => null)) as Envelope<T> | null;
  if (!res.ok || !body || !body.success) {
    throw new ApiClientError(
      body?.error?.code ?? "REQUEST_FAILED",
      body?.error?.message ?? `Request failed with status ${res.status}`,
      res.status
    );
  }
  return body.data;
}

async function downloadBlob(
  path: string,
  filename: string,
  fallbackError: string,
  allowRefresh = true
): Promise<void> {
  const headers = new Headers();
  if (inMemoryAccessToken) {
    headers.set("Authorization", `Bearer ${inMemoryAccessToken}`);
  }
  const res = await fetch(`${API_BASE}${path}`, {
    headers,
    credentials: "include",
  });
  if (res.status === 401 && allowRefresh) {
    const refreshed = await tryRefreshSession();
    if (refreshed) {
      return downloadBlob(path, filename, fallbackError, false);
    }
  }
  if (!res.ok) {
    const errBody = (await res.json().catch(() => null)) as Envelope<unknown> | null;
    throw new ApiClientError(
      errBody?.error?.code ?? "EXPORT_FAILED",
      errBody?.error?.message ?? fallbackError,
      res.status
    );
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

async function tryRefreshSession(): Promise<boolean> {
  try {
    const csrf = readCookie("codemind_csrf_token");
    const headers: Record<string, string> = {};
    if (csrf) {
      headers["X-CSRF-Token"] = csrf;
    }
    const res = await fetch(`${API_BASE}/auth/refresh`, {
      method: "POST",
      headers,
      credentials: "include",
    });
    if (!res.ok) {
      setAccessToken(null);
      return false;
    }
    const body = (await res.json()) as Envelope<AuthSessionData>;
    if (body.success && body.data?.access_token) {
      setAccessToken(body.data.access_token);
      return true;
    }
    return false;
  } catch {
    return false;
  }
}

export const apiClient = {
  health: () =>
    request<{ service: string; status: string; database: string; phase: string }>(
      "/health",
      {},
      false
    ),

  getReadiness: () => request<Readiness>("/ready", {}, false),

  getCapabilities: () => request<Capabilities>("/capabilities", {}, false),

  getNavigationSummary: () =>
    request<NavigationSummary>("/workspaces/navigation-summary"),

  register: async (payload: {
    full_name: string;
    email: string;
    password: string;
    invite_code?: string | undefined;
  }): Promise<AuthSessionData> => {
    const data = await request<AuthSessionData>(
      "/auth/register",
      { method: "POST", body: JSON.stringify(payload) },
      false
    );
    setAccessToken(data.access_token);
    return data;
  },

  login: async (payload: {
    email: string;
    password: string;
  }): Promise<AuthSessionData> => {
    const data = await request<AuthSessionData>(
      "/auth/login",
      { method: "POST", body: JSON.stringify(payload) },
      false
    );
    setAccessToken(data.access_token);
    return data;
  },

  logout: async (): Promise<void> => {
    try {
      await request<{ message: string }>("/auth/logout", { method: "POST" }, false);
    } finally {
      setAccessToken(null);
    }
  },

  verifyEmail: (token: string) =>
    request<{ message: string }>(
      "/auth/verify-email",
      { method: "POST", body: JSON.stringify({ token }) },
      false
    ),

  requestPasswordReset: (email: string) =>
    request<{ message: string; dev_token?: string | null }>(
      "/auth/password-reset/request",
      { method: "POST", body: JSON.stringify({ email }) },
      false
    ),

  confirmPasswordReset: (payload: { token: string; new_password: string }) =>
    request<{ message: string }>(
      "/auth/password-reset/confirm",
      { method: "POST", body: JSON.stringify(payload) },
      false
    ),

  getMe: () => request<User>("/users/me"),

  updateMe: (payload: { full_name: string }) =>
    request<User>("/users/me", {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  listWorkspaces: () => request<Workspace[]>("/workspaces"),

  createWorkspace: (payload: { name: string; description?: string | undefined }) =>
    request<Workspace>("/workspaces", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getWorkspace: (workspaceId: string) =>
    request<Workspace>(`/workspaces/${workspaceId}`),

  updateWorkspace: (
    workspaceId: string,
    payload: {
      name?: string | undefined;
      description?: string | undefined;
      ai_sharing_enabled?: boolean | undefined;
    }
  ) =>
    request<Workspace>(`/workspaces/${workspaceId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  listMembers: (workspaceId: string) =>
    request<WorkspaceMember[]>(`/workspaces/${workspaceId}/members`),

  addMember: (
    workspaceId: string,
    payload: { email: string; role: WorkspaceRole }
  ) =>
    request<WorkspaceMember>(`/workspaces/${workspaceId}/members`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateMemberRole: (
    workspaceId: string,
    memberUserId: string,
    role: WorkspaceRole
  ) =>
    request<WorkspaceMember>(
      `/workspaces/${workspaceId}/members/${memberUserId}`,
      {
        method: "PATCH",
        body: JSON.stringify({ role }),
      }
    ),

  listProjects: (workspaceId: string) =>
    request<Project[]>(`/workspaces/${workspaceId}/projects`),

  createProject: (
    workspaceId: string,
    payload: { name: string; description?: string | undefined }
  ) =>
    request<Project>(`/workspaces/${workspaceId}/projects`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getProject: (projectId: string) => request<Project>(`/projects/${projectId}`),

  updateProject: (
    projectId: string,
    payload: {
      name?: string | undefined;
      description?: string | undefined;
      status?: ProjectStatus | undefined;
    }
  ) =>
    request<Project>(`/projects/${projectId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  deleteProject: (projectId: string) =>
    request<{ message: string }>(`/projects/${projectId}`, {
      method: "DELETE",
    }),

  getProjectHistory: (projectId: string) =>
    request<AuditEvent[]>(`/projects/${projectId}/history`),

  listProjectRepositories: (projectId: string) =>
    request<Repository[]>(`/projects/${projectId}/repositories`),

  uploadRepositoryZip: (projectId: string, file: File, name?: string | undefined) => {
    const form = new FormData();
    form.append("file", file);
    if (name && name.trim()) {
      form.append("name", name.trim());
    }
    return request<{ repository: Repository; analysis_run: AnalysisRun }>(
      `/projects/${projectId}/repositories/upload`,
      { method: "POST", body: form }
    );
  },

  inspectGitHub: (payload: { repo_url: string; github_token?: string | undefined }) =>
    request<GitHubInspect>("/github/inspect", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  connectGitHub: (
    projectId: string,
    payload: {
      repo_url: string;
      branch?: string | undefined;
      name?: string | undefined;
      github_token?: string | undefined;
    }
  ) =>
    request<{ repository: Repository; analysis_run: AnalysisRun }>(
      `/projects/${projectId}/repositories/github`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),

  getRepository: (repoId: string) => request<Repository>(`/repositories/${repoId}`),

  triggerAnalyze: (repoId: string) =>
    request<AnalysisRun>(`/repositories/${repoId}/analyze`, { method: "POST" }),

  listProjectAnalysisRuns: (projectId: string) =>
    request<AnalysisRun[]>(`/projects/${projectId}/analysis-runs`),

  getAnalysisRun: (runId: string) => request<AnalysisRun>(`/analysis-runs/${runId}`),

  getRepositoryTree: (
    repoId: string,
    params?: {
      run_id?: string | undefined;
      search?: string | undefined;
      language?: string | undefined;
    }
  ) => {
    const qs = new URLSearchParams();
    if (params?.run_id) qs.set("run_id", params.run_id);
    if (params?.search) qs.set("search", params.search);
    if (params?.language) qs.set("language", params.language);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request<RepositoryFile[]>(`/repositories/${repoId}/tree${suffix}`);
  },

  getRepositoryFileContent: (repoId: string, fileId: string) =>
    request<RepositoryFileContent>(`/repositories/${repoId}/files/${fileId}/content`),

  getRunDependencies: (runId: string) =>
    request<DependenciesPayload>(`/analysis-runs/${runId}/dependencies`),

  getRunQuality: (runId: string) =>
    request<QualityPayload>(`/analysis-runs/${runId}/quality`),

  getRunSecurity: (
    runId: string,
    params?: { severity?: string | undefined; verification_status?: string | undefined }
  ) => {
    const qs = new URLSearchParams();
    if (params?.severity) qs.set("severity", params.severity);
    if (params?.verification_status) qs.set("verification_status", params.verification_status);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request<SecurityPayload>(`/analysis-runs/${runId}/security${suffix}`);
  },

  updateSecurityFindingStatus: (
    findingId: string,
    verification_status: VerificationStatus
  ) =>
    request<SecurityFinding>(`/security-findings/${findingId}`, {
      method: "PATCH",
      body: JSON.stringify({ verification_status }),
    }),

  getRunTechnicalDebt: (runId: string, category?: string | undefined) => {
    const suffix = category ? `?category=${encodeURIComponent(category)}` : "";
    return request<TechnicalDebtPayload>(
      `/analysis-runs/${runId}/technical-debt${suffix}`
    );
  },

  getRunArchitecture: (
    runId: string,
    params?: { node_type?: string | undefined; layer?: string | undefined }
  ) => {
    const qs = new URLSearchParams();
    if (params?.node_type) qs.set("node_type", params.node_type);
    if (params?.layer) qs.set("layer", params.layer);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request<ArchitecturePayload>(`/analysis-runs/${runId}/architecture${suffix}`);
  },

  getRunApiEndpoints: (runId: string) =>
    request<ApiEndpointsPayload>(`/analysis-runs/${runId}/api-endpoints`),

  downloadApiDocs: async (runId: string, format: "openapi" | "markdown"): Promise<void> => {
    const filename =
      format === "markdown"
        ? `api-docs-${runId.slice(0, 8)}.md`
        : `openapi-${runId.slice(0, 8)}.json`;
    await downloadBlob(
      `/analysis-runs/${runId}/api-endpoints/export?format=${format}`,
      filename,
      "Could not export API documentation."
    );
  },

  getRunDatabaseSchema: (runId: string) =>
    request<DatabaseSchemaPayload>(`/analysis-runs/${runId}/database-schema`),

  getWorkspaceAiConfig: (workspaceId: string) =>
    request<AiConfig>(`/workspaces/${workspaceId}/ai-config`),

  updateWorkspaceAiConfig: (
    workspaceId: string,
    payload: {
      allow_code_egress: boolean;
      provider: SupportedAiProvider;
      model_name?: string | undefined;
      is_enabled?: boolean | undefined;
      api_key?: string | undefined;
      clear_api_key?: boolean | undefined;
    }
  ) =>
    request<AiConfig>(`/workspaces/${workspaceId}/ai-config`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  listProjectConversations: (projectId: string) =>
    request<AiConversation[]>(`/projects/${projectId}/conversations`),

  createProjectConversation: (
    projectId: string,
    payload: { title?: string | undefined; analysis_run_id?: string | undefined }
  ) =>
    request<AiConversation>(`/projects/${projectId}/conversations`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getConversation: (conversationId: string) =>
    request<AiConversationDetail>(`/conversations/${conversationId}`),

  postConversationMessage: (
    conversationId: string,
    payload: {
      content: string;
      analysis_run_id?: string | undefined;
      require_external_llm?: boolean | undefined;
    }
  ) =>
    request<AiMessageExchange>(`/conversations/${conversationId}/messages`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getRunRefactoringRecommendations: (runId: string, category?: string | undefined) => {
    const suffix = category ? `?category=${encodeURIComponent(category)}` : "";
    return request<RefactoringRecommendationsPayload>(
      `/analysis-runs/${runId}/recommendations/refactoring${suffix}`
    );
  },

  getRunTestingRecommendations: (runId: string) =>
    request<TestRecommendationsPayload>(`/analysis-runs/${runId}/recommendations/testing`),

  analyzeChangeImpact: (
    runId: string,
    payload: { target_file: string; target_symbol?: string | undefined }
  ) =>
    request<ChangeImpact>(`/analysis-runs/${runId}/change-impact`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getRunModernizationRoadmap: (runId: string) =>
    request<ModernizationRoadmap>(`/analysis-runs/${runId}/recommendations/roadmap`),

  listRunReports: (runId: string) =>
    request<ReportSummary[]>(`/analysis-runs/${runId}/reports`),

  generateReport: (runId: string, format: "WEB" | "MARKDOWN" | "PDF") =>
    request<ReportDetail>(`/analysis-runs/${runId}/reports`, {
      method: "POST",
      body: JSON.stringify({ format }),
    }),

  getReportDetail: (reportId: string) =>
    request<ReportDetail>(`/reports/${reportId}`),

  downloadReportArtifact: async (
    reportId: string,
    format: "pdf" | "markdown" | "json"
  ): Promise<void> => {
    const ext = format === "pdf" ? "pdf" : format === "markdown" ? "md" : "json";
    await downloadBlob(
      `/reports/${reportId}/export?format=${format}`,
      `codemind-assessment-${reportId.slice(0, 8)}.${ext}`,
      "Could not export report artifact."
    );
  },

  compareProjectSnapshots: (projectId: string, baseRunId: string, targetRunId: string) =>
    request<SnapshotCompare>(
      `/projects/${projectId}/history/compare?base_run_id=${encodeURIComponent(
        baseRunId
      )}&target_run_id=${encodeURIComponent(targetRunId)}`
    ),

  listWorkspaceAuditLogs: (workspaceId: string) =>
    request<AuditEvent[]>(`/workspaces/${workspaceId}/audit-logs`),

  listAdminAuditLogs: () => request<AuditEvent[]>("/admin/audit-logs"),

  listAdminJobs: () => request<AdminJob[]>("/admin/jobs"),

  removeWorkspaceMember: (workspaceId: string, memberUserId: string) =>
    request<{ message: string }>(`/workspaces/${workspaceId}/members/${memberUserId}`, {
      method: "DELETE",
    }),
};
