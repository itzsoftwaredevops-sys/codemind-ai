"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, FolderGit2, Plus, UserPlus } from "lucide-react";
import {
  ProjectCreateInputSchema,
  WorkspaceRoleSchema,
  formatRoleLabel,
  hasMinWorkspaceRole,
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
  const [feedback, setFeedback] = React.useState<{
    tone: "success" | "error";
    text: string;
  } | null>(null);

  const workspaceQuery = useQuery({
    queryKey: ["workspaces", workspaceId],
    queryFn: () => apiClient.getWorkspace(workspaceId),
    retry: false,
  });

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
    },
    onError: (err) => {
      setFeedback({
        tone: "error",
        text: err instanceof ApiClientError ? err.message : "Could not add member.",
      });
    },
  });

  const toggleAiSharingMutation = useMutation({
    mutationFn: (enabled: boolean) =>
      apiClient.updateWorkspace(workspaceId, { ai_sharing_enabled: enabled }),
    onSuccess: () => {
      setFeedback({ tone: "success", text: "Workspace AI policy updated." });
      void queryClient.invalidateQueries({ queryKey: ["workspaces", workspaceId] });
    },
    onError: (err) => {
      setFeedback({
        tone: "error",
        text: err instanceof ApiClientError ? err.message : "Could not update policy.",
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
                        <Badge tone="blue">{formatRoleLabel(m.role)}</Badge>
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
                  <CardTitle>Workspace Privacy Policy</CardTitle>
                  <CardDescription>
                    Controls whether external LLM providers may receive sanitized code chunks in
                    later phases.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="flex items-center justify-between text-sm">
                    <span>External AI Sharing</span>
                    <Badge tone={workspace.ai_sharing_enabled ? "violet" : "neutral"}>
                      {workspace.ai_sharing_enabled ? "Enabled" : "Disabled"}
                    </Badge>
                  </div>
                  {isOwner ? (
                    <Button
                      variant="outline"
                      size="sm"
                      className="w-full"
                      onClick={() =>
                        toggleAiSharingMutation.mutate(!workspace.ai_sharing_enabled)
                      }
                      disabled={toggleAiSharingMutation.isPending}
                    >
                      {workspace.ai_sharing_enabled
                        ? "Disable External AI Egress"
                        : "Enable External AI Egress"}
                    </Button>
                  ) : (
                    <p className="text-xs text-slate-500">
                      Only the workspace owner can modify this setting.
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
