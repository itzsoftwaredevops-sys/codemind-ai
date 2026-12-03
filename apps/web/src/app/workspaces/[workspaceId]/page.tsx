"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, FolderGit2, Plus, UserPlus } from "lucide-react";
import {
  ProjectCreateInputSchema,
  SupportedAiProviderSchema,
  WorkspaceRoleSchema,
  formatRoleLabel,
  hasMinWorkspaceRole,
  type SupportedAiProvider,
  type WorkspaceRole,
} from "@codemind/shared";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
  Input,
  StatusNotice,
  Textarea,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { ApiClientError, apiClient } from "@/lib/api";

export default function WorkspaceDetailPage(): React.ReactElement {
  const params = useParams<{ workspaceId: string }>();
  const workspaceId = params.workspaceId;
  const queryClient = useQueryClient();

  const [projName, setProjName] = React.useState("");
  const [projDesc, setProjDesc] = React.useState("");
  const [memberEmail, setMemberEmail] = React.useState("");
  const [memberRole, setMemberRole] = React.useState<WorkspaceRole>("DEVELOPER");
  const [aiProvider, setAiProvider] = React.useState<SupportedAiProvider>("GEMINI");
  const [aiModel, setAiModel] = React.useState("gemini-2.0-flash");
  const [aiApiKey, setAiApiKey] = React.useState("");
  const [allowEgress, setAllowEgress] = React.useState(false);
  const [feedback, setFeedback] = React.useState<{
    tone: "success" | "error";
    text: string;
  } | null>(null);

  const workspaceQuery = useQuery({
    queryKey: ["workspaces", workspaceId],
    queryFn: () => apiClient.getWorkspace(workspaceId),
    retry: false,
  });

  const aiConfigQuery = useQuery({
    queryKey: ["workspace-ai-config", workspaceId],
    queryFn: () => apiClient.getWorkspaceAiConfig(workspaceId),
    enabled: Boolean(workspaceQuery.data),
  });

  React.useEffect(() => {
    if (aiConfigQuery.data) {
      setAiProvider(aiConfigQuery.data.provider);
      setAiModel(aiConfigQuery.data.model_name);
      setAllowEgress(aiConfigQuery.data.allow_code_egress);
    }
  }, [aiConfigQuery.data]);

  const projectsQuery = useQuery({
    queryKey: ["projects", workspaceId],
    queryFn: () => apiClient.listProjects(workspaceId),
    enabled: Boolean(workspaceQuery.data),
  });

  const membersQuery = useQuery({
    queryKey: ["workspace-members", workspaceId],
    queryFn: () => apiClient.listMembers(workspaceId),
    enabled: Boolean(workspaceQuery.data),
  });

  const canManageAudit = workspaceQuery.data
    ? hasMinWorkspaceRole(workspaceQuery.data.role, "ADMIN")
    : false;

  const auditLogsQuery = useQuery({
    queryKey: ["workspace-audit-logs", workspaceId],
    queryFn: () => apiClient.listWorkspaceAuditLogs(workspaceId),
    enabled: Boolean(workspaceQuery.data) && canManageAudit,
  });

  const createProjectMutation = useMutation({
    mutationFn: (payload: { name: string; description?: string | undefined }) =>
      apiClient.createProject(workspaceId, payload),
    onSuccess: () => {
      setProjName("");
      setProjDesc("");
      setFeedback({ tone: "success", text: "Project created successfully." });
      void queryClient.invalidateQueries({ queryKey: ["projects", workspaceId] });
      void queryClient.invalidateQueries({ queryKey: ["workspaces", workspaceId] });
    },
    onError: (err) => {
      setFeedback({
        tone: "error",
        text: err instanceof ApiClientError ? err.message : "Could not create project.",
      });
    },
  });

  const addMemberMutation = useMutation({
    mutationFn: (payload: { email: string; role: WorkspaceRole }) =>
      apiClient.addMember(workspaceId, payload),
    onSuccess: () => {
      setMemberEmail("");
      setFeedback({ tone: "success", text: "Workspace member added." });
      void queryClient.invalidateQueries({ queryKey: ["workspace-members", workspaceId] });
      void queryClient.invalidateQueries({ queryKey: ["workspaces", workspaceId] });
      void queryClient.invalidateQueries({ queryKey: ["workspace-audit-logs", workspaceId] });
    },
    onError: (err) => {
      setFeedback({
        tone: "error",
        text: err instanceof ApiClientError ? err.message : "Could not add member.",
      });
    },
  });

  const removeMemberMutation = useMutation({
    mutationFn: (memberUserId: string) =>
      apiClient.removeWorkspaceMember(workspaceId, memberUserId),
    onSuccess: () => {
      setFeedback({ tone: "success", text: "Workspace member removed." });
      void queryClient.invalidateQueries({ queryKey: ["workspace-members", workspaceId] });
      void queryClient.invalidateQueries({ queryKey: ["workspaces", workspaceId] });
      void queryClient.invalidateQueries({ queryKey: ["workspace-audit-logs", workspaceId] });
    },
    onError: (err) => {
      setFeedback({
        tone: "error",
        text: err instanceof ApiClientError ? err.message : "Could not remove member.",
      });
    },
  });

  const saveAiConfigMutation = useMutation({
    mutationFn: (payload: {
      allow_code_egress: boolean;
      provider: SupportedAiProvider;
      model_name?: string | undefined;
      api_key?: string | undefined;
      clear_api_key?: boolean | undefined;
    }) => apiClient.updateWorkspaceAiConfig(workspaceId, payload),
    onSuccess: () => {
      setAiApiKey("");
      setFeedback({ tone: "success", text: "Workspace AI provider and privacy policy saved." });
      void queryClient.invalidateQueries({ queryKey: ["workspace-ai-config", workspaceId] });
      void queryClient.invalidateQueries({ queryKey: ["workspaces", workspaceId] });
    },
    onError: (err) => {
      setFeedback({
        tone: "error",
        text: err instanceof ApiClientError ? err.message : "Could not update AI configuration.",
      });
    },
  });

  const workspace = workspaceQuery.data;

  if (workspaceQuery.error) {
    const err = workspaceQuery.error;
    return (
      <AppShell title="Workspace Access">
        <div className="space-y-4">
          <StatusNotice
            tone="error"
            title={err instanceof ApiClientError && err.status === 403 ? "Access Denied" : "Error"}
            message={err instanceof Error ? err.message : "Unable to load workspace."}
          />
          <Link href="/workspaces">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-4 w-4" />
              Back to Workspaces
            </Button>
          </Link>
        </div>
      </AppShell>
    );
  }

  const canCreateProject = workspace ? hasMinWorkspaceRole(workspace.role, "DEVELOPER") : false;
  const canManageMembers = workspace ? hasMinWorkspaceRole(workspace.role, "ADMIN") : false;
  const isOwner = workspace ? hasMinWorkspaceRole(workspace.role, "WORKSPACE_OWNER") : false;

  return (
    <AppShell
      title={workspace?.name ?? "Loading Workspace..."}
      subtitle={workspace?.description ?? "Workspace projects and team access control"}
      actions={
        <Link href="/workspaces">
          <Button variant="outline" size="sm">
            <ArrowLeft className="h-4 w-4" />
            All Workspaces
          </Button>
        </Link>
      }
    >
      {workspaceQuery.isLoading ? (
        <p className="text-sm text-slate-400">Loading workspace...</p>
      ) : workspace ? (
        <div className="space-y-6">
          {feedback ? <StatusNotice tone={feedback.tone} message={feedback.text} /> : null}

          <div className="grid gap-6 lg:grid-cols-3">
            <div className="space-y-6 lg:col-span-2">
              <Card>
                <CardHeader>
                  <CardTitle>Projects</CardTitle>
                  <CardDescription>
                    Repositories and modernization initiatives inside {workspace.name}.
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  {projectsQuery.isLoading ? (
                    <p className="text-sm text-slate-400">Loading projects...</p>
                  ) : (projectsQuery.data?.length ?? 0) === 0 ? (
                    <EmptyState
                      icon={<FolderGit2 className="h-5 w-5" />}
                      title="No projects in this workspace"
                      description="Create a project to prepare for repository ingestion and analysis."
                    />
                  ) : (
                    <div className="space-y-3">
                      {projectsQuery.data?.map((proj) => (
                        <Link
                          key={proj.id}
                          href={`/projects/${proj.id}`}
                          className="flex items-center justify-between rounded-md border border-slate-800 bg-slate-950/60 p-4 transition-colors hover:border-blue-500/40"
                        >
                          <div>
                            <div className="flex items-center gap-2">
                              <span className="font-medium text-slate-100">{proj.name}</span>
                              <Badge tone={proj.status === "ACTIVE" ? "green" : "amber"}>
                                {proj.status}
                              </Badge>
                            </div>
                            <p className="mt-1 text-xs text-slate-400">
                              {proj.description ?? "No description"}
                            </p>
                          </div>
                          <span className="text-xs text-blue-400">Manage →</span>
                        </Link>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Workspace Members</CardTitle>
                  <CardDescription>
                    Role-based access control enforced on backend endpoints.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="divide-y divide-slate-800 rounded-md border border-slate-800">
                    {membersQuery.data?.map((m) => (
                      <div
                        key={m.id}
                        className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 text-sm"
                      >
                        <div>
                          <p className="font-medium text-slate-200">{m.full_name}</p>
                          <p className="text-xs text-slate-400">{m.email}</p>
                        </div>
                        <div className="flex items-center gap-2">
                          <Badge tone="blue">{formatRoleLabel(m.role)}</Badge>
                          {canManageMembers && m.role !== "WORKSPACE_OWNER" ? (
                            <Button
                              variant="outline"
                              size="sm"
                              disabled={removeMemberMutation.isPending}
                              onClick={() => removeMemberMutation.mutate(m.user_id)}
                            >
                              Remove
                            </Button>
                          ) : null}
                        </div>
                      </div>
                    ))}
                  </div>

                  {canManageMembers ? (
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        addMemberMutation.mutate({ email: memberEmail, role: memberRole });
                      }}
                      className="flex flex-wrap items-end gap-2 border-t border-slate-800 pt-4"
                    >
                      <div className="min-w-[200px] flex-1 space-y-1">
                        <label className="text-xs text-slate-400">Registered user email</label>
                        <Input
                          type="email"
                          placeholder="teammate@company.com"
                          value={memberEmail}
                          onChange={(e) => setMemberEmail(e.target.value)}
                          required
                        />
                      </div>
                      <div className="space-y-1">
                        <label className="text-xs text-slate-400">Role</label>
                        <select
                          value={memberRole}
                          onChange={(e) =>
                            setMemberRole(WorkspaceRoleSchema.parse(e.target.value))
                          }
                          className="h-9 rounded-md border border-slate-700 bg-slate-950 px-3 text-sm text-slate-100"
                        >
                          <option value="VIEWER">Viewer</option>
                          <option value="DEVELOPER">Developer</option>
                          <option value="ADMIN">Admin</option>
                        </select>
                      </div>
                      <Button type="submit" size="md" disabled={addMemberMutation.isPending}>
                        <UserPlus className="h-4 w-4" />
                        Add member
                      </Button>
                    </form>
                  ) : null}
                </CardContent>
              </Card>

              {canManageMembers ? (
                <Card>
                  <CardHeader>
                    <CardTitle>Workspace Audit Trail</CardTitle>
                    <CardDescription>
                      Immutable security and lifecycle events recorded for this workspace (ADMIN+).
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    {(auditLogsQuery.data?.length ?? 0) === 0 ? (
                      <p className="text-xs text-slate-500">No audit events recorded yet.</p>
                    ) : (
                      <div className="max-h-72 divide-y divide-slate-800 overflow-y-auto rounded-md border border-slate-800">
                        {auditLogsQuery.data?.slice(0, 25).map((ev) => (
                          <div
                            key={ev.id}
                            className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 text-xs"
                          >
                            <div>
                              <span className="font-mono font-semibold text-blue-300">
                                {ev.action}
                              </span>
                              <span className="ml-2 text-slate-400">
                                ({ev.resource_type}
                                {ev.resource_id ? ` · ${ev.resource_id.slice(0, 8)}` : ""})
                              </span>
                            </div>
                            <span className="text-slate-500">
                              {new Date(ev.created_at).toLocaleString()}
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </CardContent>
                </Card>
              ) : null}
            </div>

            <div className="space-y-6">
              <Card>
                <CardHeader>
                  <CardTitle>Create Project</CardTitle>
                  <CardDescription>
                    {canCreateProject
                      ? "Add a repository project to this workspace."
                      : "Viewer role cannot create projects."}
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      const parsed = ProjectCreateInputSchema.safeParse({
                        name: projName,
                        description: projDesc || undefined,
                      });
                      if (!parsed.success) {
                        setFeedback({
                          tone: "error",
                          text: parsed.error.issues[0]?.message ?? "Invalid project details",
                        });
                        return;
                      }
                      createProjectMutation.mutate(parsed.data);
                    }}
                    className="space-y-3"
                  >
                    <Input
                      placeholder="Project name (e.g. Payments API)"
                      value={projName}
                      onChange={(e) => setProjName(e.target.value)}
                      disabled={!canCreateProject}
                      required
                    />
                    <Textarea
                      placeholder="Optional description"
                      value={projDesc}
                      onChange={(e) => setProjDesc(e.target.value)}
                      disabled={!canCreateProject}
                    />
                    <Button
                      type="submit"
                      className="w-full"
                      disabled={!canCreateProject || createProjectMutation.isPending}
                    >
                      <Plus className="h-4 w-4" />
                      Create Project
                    </Button>
                  </form>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>AI Provider & Privacy Policy</CardTitle>
                  <CardDescription>
                    Controls external LLM opt-in (`allow_code_egress`), active provider, and
                    encrypted API keys.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="flex items-center justify-between text-sm">
                    <span>External AI Egress</span>
                    <Badge tone={workspace.ai_sharing_enabled ? "violet" : "green"}>
                      {workspace.ai_sharing_enabled ? "Opted In" : "Local Only"}
                    </Badge>
                  </div>
                  {aiConfigQuery.data ? (
                    <div className="flex items-center justify-between text-xs text-slate-400">
                      <span>API Key Status</span>
                      <span className="font-mono">
                        {aiConfigQuery.data.has_api_key
                          ? `Configured (${aiConfigQuery.data.key_hint ?? "active"})`
                          : "Not set"}
                      </span>
                    </div>
                  ) : null}

                  {isOwner ? (
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        saveAiConfigMutation.mutate({
                          allow_code_egress: allowEgress,
                          provider: aiProvider,
                          model_name: aiModel.trim() || undefined,
                          api_key: aiApiKey.trim() || undefined,
                        });
                      }}
                      className="space-y-3 border-t border-slate-800 pt-3"
                    >
                      <label className="flex items-center gap-2 text-xs text-slate-200">
                        <input
                          type="checkbox"
                          checked={allowEgress}
                          onChange={(e) => setAllowEgress(e.target.checked)}
                          className="h-3.5 w-3.5 rounded border-slate-700 bg-slate-900"
                        />
                        Allow external LLM code egress
                      </label>
                      <div className="space-y-1">
                        <label className="text-[11px] text-slate-400">Provider</label>
                        <select
                          value={aiProvider}
                          onChange={(e) => {
                            const next = SupportedAiProviderSchema.parse(e.target.value);
                            setAiProvider(next);
                            if (next === "GEMINI") setAiModel("gemini-2.0-flash");
                            if (next === "CLAUDE") setAiModel("claude-3-5-sonnet-latest");
                            if (next === "OPENAI") setAiModel("gpt-4o-mini");
                          }}
                          className="w-full rounded-md border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-slate-100"
                        >
                          <option value="GEMINI">Google Gemini</option>
                          <option value="CLAUDE">Anthropic Claude</option>
                          <option value="OPENAI">OpenAI</option>
                        </select>
                      </div>
                      <div className="space-y-1">
                        <label className="text-[11px] text-slate-400">Model</label>
                        <Input
                          value={aiModel}
                          onChange={(e) => setAiModel(e.target.value)}
                          placeholder="Model identifier"
                        />
                      </div>
                      <div className="space-y-1">
                        <label className="text-[11px] text-slate-400">
                          Replace API Key (encrypted at rest)
                        </label>
                        <Input
                          type="password"
                          value={aiApiKey}
                          onChange={(e) => setAiApiKey(e.target.value)}
                          placeholder="Leave blank to keep existing key"
                        />
                      </div>
                      <div className="flex flex-wrap gap-2">
                        <Button
                          type="submit"
                          size="sm"
                          className="flex-1"
                          disabled={saveAiConfigMutation.isPending}
                        >
                          {saveAiConfigMutation.isPending ? "Saving..." : "Save AI Config"}
                        </Button>
                        {aiConfigQuery.data?.has_api_key ? (
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            disabled={saveAiConfigMutation.isPending}
                            onClick={() =>
                              saveAiConfigMutation.mutate({
                                allow_code_egress: allowEgress,
                                provider: aiProvider,
                                model_name: aiModel.trim() || undefined,
                                clear_api_key: true,
                              })
                            }
                          >
                            Clear Key
                          </Button>
                        ) : null}
                      </div>
                    </form>
                  ) : (
                    <p className="text-xs text-slate-500">
                      Only the workspace owner can modify external AI egress and provider keys.
                    </p>
                  )}
                </CardContent>
              </Card>
            </div>
          </div>
        </div>
      ) : null}
    </AppShell>
  );
}
