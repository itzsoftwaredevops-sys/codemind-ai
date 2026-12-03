"use client";

import * as React from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Archive,
  ArrowLeft,
  ArrowRight,
  FolderGit2,
  GitBranch,
  History,
  RefreshCw,
  Trash2,
  UploadCloud,
} from "lucide-react";
import {
  hasMinWorkspaceRole,
  type GitHubInspect,
  type ProjectStatus,
} from "@codemind/shared";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  StatusNotice,
  Textarea,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { ApiClientError, apiClient } from "@/lib/api";

export default function ProjectDetailPage(): React.ReactElement {
  const params = useParams<{ projectId: string }>();
  const projectId = params.projectId;
  const router = useRouter();
  const queryClient = useQueryClient();

  const [name, setName] = React.useState("");
  const [description, setDescription] = React.useState("");
  const [confirmDeleteText, setConfirmDeleteText] = React.useState("");
  const [ingestTab, setIngestTab] = React.useState<"zip" | "github">("zip");
  const [zipFile, setZipFile] = React.useState<File | null>(null);
  const [repoNameOverride, setRepoNameOverride] = React.useState("");
  const [githubUrl, setGithubUrl] = React.useState("");
  const [githubToken, setGithubToken] = React.useState("");
  const [githubBranch, setGithubBranch] = React.useState("");
  const [inspectedGitHub, setInspectedGitHub] = React.useState<GitHubInspect | null>(null);
  const [feedback, setFeedback] = React.useState<{
    tone: "success" | "error";
    text: string;
  } | null>(null);

  const projectQuery = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => apiClient.getProject(projectId),
    retry: false,
  });

  const project = projectQuery.data;

  const workspaceQuery = useQuery({
    queryKey: ["workspaces", project?.workspace_id],
    queryFn: () => apiClient.getWorkspace(project!.workspace_id),
    enabled: Boolean(project?.workspace_id),
  });

  const reposQuery = useQuery({
    queryKey: ["project-repos", projectId],
    queryFn: () => apiClient.listProjectRepositories(projectId),
    enabled: Boolean(project),
  });

  const runsQuery = useQuery({
    queryKey: ["project-runs", projectId],
    queryFn: () => apiClient.listProjectAnalysisRuns(projectId),
    enabled: Boolean(project),
    refetchInterval: (query) => {
      const items = query.state.data ?? [];
      const hasActive = items.some((r) => r.status === "QUEUED" || r.status === "RUNNING");
      return hasActive ? 2000 : false;
    },
  });

  const historyQuery = useQuery({
    queryKey: ["project-history", projectId],
    queryFn: () => apiClient.getProjectHistory(projectId),
    enabled: Boolean(project),
  });

  React.useEffect(() => {
    if (project) {
      setName(project.name);
      setDescription(project.description ?? "");
    }
  }, [project]);

  const uploadZipMutation = useMutation({
    mutationFn: () => {
      if (!zipFile) throw new Error("Choose a .zip archive first.");
      return apiClient.uploadRepositoryZip(projectId, zipFile, repoNameOverride || undefined);
    },
    onSuccess: () => {
      setZipFile(null);
      setRepoNameOverride("");
      setFeedback({ tone: "success", text: "Repository ZIP uploaded and queued for ingestion." });
      void queryClient.invalidateQueries({ queryKey: ["project-repos", projectId] });
      void queryClient.invalidateQueries({ queryKey: ["project-runs", projectId] });
    },
    onError: (err) => {
      setFeedback({
        tone: "error",
        text: err instanceof ApiClientError ? err.message : "ZIP upload failed.",
      });
    },
  });

  const inspectGitHubMutation = useMutation({
    mutationFn: () =>
      apiClient.inspectGitHub({
        repo_url: githubUrl,
        github_token: githubToken || undefined,
      }),
    onSuccess: (info) => {
      setInspectedGitHub(info);
      setGithubBranch(info.default_branch);
      setFeedback({
        tone: "success",
        text: `Discovered ${info.full_name} (${info.branches.length} branches).`,
      });
    },
    onError: (err) => {
      setInspectedGitHub(null);
      setFeedback({
        tone: "error",
        text: err instanceof ApiClientError ? err.message : "GitHub inspection failed.",
      });
    },
  });

  const connectGitHubMutation = useMutation({
    mutationFn: () =>
      apiClient.connectGitHub(projectId, {
        repo_url: githubUrl,
        branch: githubBranch || undefined,
        github_token: githubToken || undefined,
      }),
    onSuccess: () => {
      setGithubToken("");
      setFeedback({ tone: "success", text: "GitHub repository connected and ingestion started." });
      void queryClient.invalidateQueries({ queryKey: ["project-repos", projectId] });
      void queryClient.invalidateQueries({ queryKey: ["project-runs", projectId] });
    },
    onError: (err) => {
      setFeedback({
        tone: "error",
        text: err instanceof ApiClientError ? err.message : "GitHub connection failed.",
      });
    },
  });

  const reanalyzeMutation = useMutation({
    mutationFn: (repoId: string) => apiClient.triggerAnalyze(repoId),
    onSuccess: () => {
      setFeedback({ tone: "success", text: "Analysis run started." });
      void queryClient.invalidateQueries({ queryKey: ["project-runs", projectId] });
    },
    onError: (err) => {
      setFeedback({
        tone: "error",
        text: err instanceof ApiClientError ? err.message : "Could not trigger analysis.",
      });
    },
  });

  const updateMutation = useMutation({
    mutationFn: (payload: {
      name?: string | undefined;
      description?: string | undefined;
      status?: ProjectStatus | undefined;
    }) => apiClient.updateProject(projectId, payload),
    onSuccess: () => {
      setFeedback({ tone: "success", text: "Project updated." });
      void queryClient.invalidateQueries({ queryKey: ["project", projectId] });
      void queryClient.invalidateQueries({ queryKey: ["project-history", projectId] });
      if (project) {
        void queryClient.invalidateQueries({ queryKey: ["projects", project.workspace_id] });
      }
    },
    onError: (err) => {
      setFeedback({
        tone: "error",
        text: err instanceof ApiClientError ? err.message : "Update failed.",
      });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => apiClient.deleteProject(projectId),
    onSuccess: () => {
      if (project) {
        void queryClient.invalidateQueries({ queryKey: ["projects", project.workspace_id] });
        router.push(`/workspaces/${project.workspace_id}`);
      } else {
        router.push("/projects");
      }
    },
    onError: (err) => {
      setFeedback({
        tone: "error",
        text: err instanceof ApiClientError ? err.message : "Deletion failed.",
      });
    },
  });

  if (projectQuery.error) {
    const err = projectQuery.error;
    return (
      <AppShell title="Project Access">
        <div className="space-y-4">
          <StatusNotice
            tone="error"
            title={err instanceof ApiClientError && err.status === 403 ? "Access Denied" : "Error"}
            message={err instanceof Error ? err.message : "Unable to load project."}
          />
          <Link href="/projects">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-4 w-4" />
              Back to Projects
            </Button>
          </Link>
        </div>
      </AppShell>
    );
  }

  const role = workspaceQuery.data?.role ?? "VIEWER";
  const canEdit = hasMinWorkspaceRole(role, "DEVELOPER");
  const canDelete = hasMinWorkspaceRole(role, "ADMIN");
  const repositories = reposQuery.data ?? [];
  const runs = runsQuery.data ?? [];

  return (
    <AppShell
      title={project?.name ?? "Loading Project..."}
      subtitle={project ? `Slug: ${project.slug}` : undefined}
      actions={
        project ? (
          <Link href={`/workspaces/${project.workspace_id}`}>
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-4 w-4" />
              Workspace
            </Button>
          </Link>
        ) : null
      }
    >
      {projectQuery.isLoading || !project ? (
        <p className="text-sm text-slate-400">Loading project...</p>
      ) : (
        <div className="space-y-6">
          {feedback ? <StatusNotice tone={feedback.tone} message={feedback.text} /> : null}

          <div className="grid gap-6 lg:grid-cols-3">
            <div className="space-y-6 lg:col-span-2">
              <Card>
                <CardHeader>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <CardTitle>Repository Ingestion</CardTitle>
                      <CardDescription>
                        Upload a ZIP archive or connect a GitHub repository. Source is never
                        executed.
                      </CardDescription>
                    </div>
                    <div className="flex rounded-md border border-slate-800 bg-slate-950 p-1">
                      <button
                        type="button"
                        onClick={() => setIngestTab("zip")}
                        className={`rounded px-3 py-1 text-xs font-medium transition-colors ${
                          ingestTab === "zip"
                            ? "bg-blue-600 text-white"
                            : "text-slate-400 hover:text-slate-200"
                        }`}
                      >
                        ZIP Upload
                      </button>
                      <button
                        type="button"
                        onClick={() => setIngestTab("github")}
                        className={`rounded px-3 py-1 text-xs font-medium transition-colors ${
                          ingestTab === "github"
                            ? "bg-blue-600 text-white"
                            : "text-slate-400 hover:text-slate-200"
                        }`}
                      >
                        GitHub Repo
                      </button>
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  {!canEdit ? (
                    <StatusNotice
                      tone="info"
                      message="Developer or higher workspace role is required to upload or connect repositories."
                    />
                  ) : ingestTab === "zip" ? (
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        uploadZipMutation.mutate();
                      }}
                      className="space-y-4"
                    >
                      <div className="space-y-1.5">
                        <label className="text-xs font-medium text-slate-300">
                          Repository ZIP archive (.zip)
                        </label>
                        <input
                          type="file"
                          accept=".zip"
                          onChange={(e) => setZipFile(e.target.files?.[0] ?? null)}
                          className="block w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-300 file:mr-3 file:rounded file:border-0 file:bg-slate-800 file:px-3 file:py-1 file:text-xs file:font-medium file:text-slate-200"
                          required
                        />
                      </div>
                      <div className="space-y-1.5">
                        <label className="text-xs font-medium text-slate-300">
                          Repository display name (optional)
                        </label>
                        <Input
                          placeholder="e.g. billing-service"
                          value={repoNameOverride}
                          onChange={(e) => setRepoNameOverride(e.target.value)}
                        />
                      </div>
                      <Button
                        type="submit"
                        disabled={!zipFile || uploadZipMutation.isPending}
                      >
                        <UploadCloud className="h-4 w-4" />
                        {uploadZipMutation.isPending ? "Uploading..." : "Upload & Index ZIP"}
                      </Button>
                    </form>
                  ) : (
                    <div className="space-y-4">
                      <div className="space-y-1.5">
                        <label className="text-xs font-medium text-slate-300">
                          GitHub repository URL or owner/repo
                        </label>
                        <div className="flex gap-2">
                          <Input
                            placeholder="https://github.com/fastapi/fastapi"
                            value={githubUrl}
                            onChange={(e) => setGithubUrl(e.target.value)}
                          />
                          <Button
                            variant="secondary"
                            disabled={!githubUrl.trim() || inspectGitHubMutation.isPending}
                            onClick={() => inspectGitHubMutation.mutate()}
                          >
                            Inspect
                          </Button>
                        </div>
                      </div>
                      <div className="space-y-1.5">
                        <label className="text-xs font-medium text-slate-300">
                          Personal Access Token (optional, private repos only — never stored)
                        </label>
                        <Input
                          type="password"
                          placeholder="github_pat_..."
                          value={githubToken}
                          onChange={(e) => setGithubToken(e.target.value)}
                        />
                      </div>

                      {inspectedGitHub ? (
                        <div className="space-y-3 rounded-md border border-slate-800 bg-slate-950/70 p-3 text-xs">
                          <div className="flex items-center justify-between">
                            <span className="font-medium text-slate-200">
                              {inspectedGitHub.full_name}
                            </span>
                            <Badge tone={inspectedGitHub.is_private ? "amber" : "green"}>
                              {inspectedGitHub.is_private ? "Private" : "Public"}
                            </Badge>
                          </div>
                          <div className="space-y-1">
                            <label className="text-slate-400">Branch</label>
                            <select
                              value={githubBranch}
                              onChange={(e) => setGithubBranch(e.target.value)}
                              className="h-9 w-full rounded-md border border-slate-700 bg-slate-900 px-3 text-xs text-slate-100"
                            >
                              {inspectedGitHub.branches.map((b) => (
                                <option key={b.name} value={b.name}>
                                  {b.name}
                                </option>
                              ))}
                            </select>
                          </div>
                        </div>
                      ) : null}

                      <Button
                        disabled={!githubUrl.trim() || connectGitHubMutation.isPending}
                        onClick={() => connectGitHubMutation.mutate()}
                      >
                        <GitBranch className="h-4 w-4" />
                        {connectGitHubMutation.isPending ? "Connecting..." : "Connect & Ingest"}
                      </Button>
                    </div>
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Repositories &amp; Ingestion Runs</CardTitle>
                  <CardDescription>
                    Real indexed files, detected languages, frameworks, and job progress.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  {repositories.length === 0 ? (
                    <p className="text-xs text-slate-400">
                      No repositories ingested for this project yet.
                    </p>
                  ) : (
                    <div className="space-y-3">
                      {repositories.map((repo) => (
                        <div
                          key={repo.id}
                          className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-slate-800 bg-slate-950/60 p-4"
                        >
                          <div>
                            <div className="flex items-center gap-2">
                              <FolderGit2 className="h-4 w-4 text-blue-400" />
                              <span className="font-medium text-slate-100">{repo.name}</span>
                              <Badge tone={repo.source_type === "GITHUB" ? "violet" : "blue"}>
                                {repo.source_type}
                              </Badge>
                              <Badge tone="neutral">{repo.default_branch}</Badge>
                            </div>
                            {repo.remote_url ? (
                              <p className="mt-1 text-xs text-slate-400">{repo.remote_url}</p>
                            ) : null}
                          </div>
                          <div className="flex items-center gap-2">
                            {canEdit ? (
                              <Button
                                variant="outline"
                                size="sm"
                                disabled={reanalyzeMutation.isPending}
                                onClick={() => reanalyzeMutation.mutate(repo.id)}
                              >
                                <RefreshCw className="h-3.5 w-3.5" />
                                Re-index
                              </Button>
                            ) : null}
                            <Link href={`/repositories/${repo.id}`}>
                              <Button size="sm">
                                Explorer
                                <ArrowRight className="h-3.5 w-3.5" />
                              </Button>
                            </Link>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                  {runs.length > 0 ? (
                    <div className="space-y-3 border-t border-slate-800 pt-4">
                      <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                        Recent Ingestion Runs
                      </p>
                      {runs.map((run) => {
                        const job = run.jobs[0];
                        return (
                          <div
                            key={run.id}
                            className="space-y-2 rounded-md border border-slate-800 bg-slate-950/50 p-3 text-xs"
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <div className="flex items-center gap-2">
                                <Badge
                                  tone={
                                    run.status === "COMPLETED"
                                      ? "green"
                                      : run.status === "FAILED"
                                      ? "red"
                                      : "blue"
                                  }
                                >
                                  {run.status}
                                </Badge>
                                {job ? (
                                  <span className="text-slate-400">
                                    {job.stage}: {job.progress_pct}%
                                  </span>
                                ) : null}
                              </div>
                              <span className="text-slate-500">
                                {new Date(run.created_at).toLocaleString()}
                              </span>
                            </div>

                            {run.error_message ? (
                              <p className="text-rose-300">{run.error_message}</p>
                            ) : null}

                            {run.status === "COMPLETED" ? (
                              <div className="flex flex-wrap gap-2 pt-1">
                                <Link href={`/analysis/${run.id}/dependencies`}>
                                  <Button variant="outline" size="sm">
                                    Dependencies
                                  </Button>
                                </Link>
                                <Link href={`/analysis/${run.id}/quality`}>
                                  <Button variant="outline" size="sm">
                                    Code Quality
                                  </Button>
                                </Link>
                                <Link href={`/analysis/${run.id}/security`}>
                                  <Button variant="outline" size="sm">
                                    Security
                                  </Button>
                                </Link>
                                <Link href={`/analysis/${run.id}/technical-debt`}>
                                  <Button variant="outline" size="sm">
                                    Tech Debt
                                  </Button>
                                </Link>
                                <Link href={`/analysis/${run.id}/architecture`}>
                                  <Button variant="outline" size="sm">
                                    Architecture
                                  </Button>
                                </Link>
                                <Link href={`/analysis/${run.id}/api`}>
                                  <Button variant="outline" size="sm">
                                    API Docs
                                  </Button>
                                </Link>
                                <Link href={`/analysis/${run.id}/database`}>
                                  <Button variant="outline" size="sm">
                                    DB Schema
                                  </Button>
                                </Link>
                                <Link href={`/analysis/${run.id}/copilot`}>
                                  <Button variant="outline" size="sm">
                                    AI Copilot
                                  </Button>
                                </Link>
                                <Link href={`/analysis/${run.id}/recommendations`}>
                                  <Button variant="outline" size="sm">
                                    Modernization
                                  </Button>
                                </Link>
                                <Link href={`/analysis/${run.id}/reports`}>
                                  <Button variant="outline" size="sm">
                                    Reports
                                  </Button>
                                </Link>
                                <Link href={`/projects/${projectId}/compare`}>
                                  <Button variant="outline" size="sm">
                                    Compare
                                  </Button>
                                </Link>
                              </div>
                            ) : null}

                            {run.detected_languages.length > 0 ? (
                              <div className="flex flex-wrap gap-1.5 pt-1">
                                {run.detected_languages.map((dl) => (
                                  <Badge
                                    key={dl.id}
                                    tone={dl.support_tier === "FULL" ? "blue" : "neutral"}
                                  >
                                    {dl.language} ({dl.file_count} files) · {dl.support_tier}
                                    {dl.frameworks.length > 0
                                      ? ` · ${dl.frameworks.join(", ")}`
                                      : ""}
                                  </Badge>
                                ))}
                              </div>
                            ) : null}
                          </div>
                        );
                      })}
                    </div>
                  ) : null}
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <div className="flex items-center gap-2">
                    <History className="h-4 w-4 text-slate-400" />
                    <CardTitle>Project Audit History</CardTitle>
                  </div>
                  <CardDescription>
                    Recorded lifecycle actions from backend audit logs.
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  {historyQuery.isLoading ? (
                    <p className="text-sm text-slate-400">Loading history...</p>
                  ) : (historyQuery.data?.length ?? 0) === 0 ? (
                    <p className="text-xs text-slate-500">No events recorded yet.</p>
                  ) : (
                    <div className="divide-y divide-slate-800 rounded-md border border-slate-800">
                      {historyQuery.data?.map((ev) => (
                        <div
                          key={ev.id}
                          className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 text-xs"
                        >
                          <div>
                            <span className="font-medium text-slate-200">{ev.action}</span>
                            <span className="ml-2 text-slate-400">
                              {JSON.stringify(ev.details)}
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
            </div>

            <div className="space-y-6">
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <CardTitle>Project Settings</CardTitle>
                    <Badge tone={project.status === "ACTIVE" ? "green" : "amber"}>
                      {project.status}
                    </Badge>
                  </div>
                </CardHeader>
                <CardContent className="space-y-4">
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      updateMutation.mutate({ name, description });
                    }}
                    className="space-y-3"
                  >
                    <div className="space-y-1">
                      <label className="text-xs text-slate-400">Project name</label>
                      <Input
                        value={name}
                        onChange={(e) => setName(e.target.value)}
                        disabled={!canEdit}
                        required
                      />
                    </div>
                    <div className="space-y-1">
                      <label className="text-xs text-slate-400">Description</label>
                      <Textarea
                        value={description}
                        onChange={(e) => setDescription(e.target.value)}
                        disabled={!canEdit}
                      />
                    </div>
                    <Button
                      type="submit"
                      className="w-full"
                      disabled={!canEdit || updateMutation.isPending}
                    >
                      Save changes
                    </Button>
                  </form>

                  {canEdit ? (
                    <Button
                      variant="outline"
                      className="w-full"
                      onClick={() =>
                        updateMutation.mutate({
                          status: project.status === "ACTIVE" ? "ARCHIVED" : "ACTIVE",
                        })
                      }
                      disabled={updateMutation.isPending}
                    >
                      <Archive className="h-4 w-4" />
                      {project.status === "ACTIVE" ? "Archive Project" : "Restore Project"}
                    </Button>
                  ) : null}
                </CardContent>
              </Card>

              <Card className="border-rose-900/50">
                <CardHeader>
                  <CardTitle className="text-rose-300">Danger Zone</CardTitle>
                  <CardDescription>
                    {canDelete
                      ? `Type "${project.name}" to permanently delete this project.`
                      : "Admin or Owner role required to delete projects."}
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-3">
                  <Input
                    placeholder={project.name}
                    value={confirmDeleteText}
                    onChange={(e) => setConfirmDeleteText(e.target.value)}
                    disabled={!canDelete}
                  />
                  <Button
                    variant="danger"
                    className="w-full"
                    disabled={
                      !canDelete ||
                      confirmDeleteText !== project.name ||
                      deleteMutation.isPending
                    }
                    onClick={() => deleteMutation.mutate()}
                  >
                    <Trash2 className="h-4 w-4" />
                    Delete Project
                  </Button>
                </CardContent>
              </Card>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
