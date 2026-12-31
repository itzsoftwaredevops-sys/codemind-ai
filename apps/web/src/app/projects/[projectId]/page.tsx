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
  buttonClasses,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  Select,
  Skeleton,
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

  const invalidateProject = (): void => {
    void queryClient.invalidateQueries({ queryKey: ["project-repos", projectId] });
    void queryClient.invalidateQueries({ queryKey: ["project-runs", projectId] });
    void queryClient.invalidateQueries({ queryKey: ["project-history", projectId] });
    void queryClient.invalidateQueries({ queryKey: ["navigation-summary"] });
  };

  const uploadZipMutation = useMutation({
    mutationFn: () => {
      if (!zipFile) throw new Error("Choose a .zip archive first.");
      return apiClient.uploadRepositoryZip(projectId, zipFile, repoNameOverride || undefined);
    },
    onSuccess: () => {
      setZipFile(null);
      setRepoNameOverride("");
      setFeedback({ tone: "success", text: "Repository ZIP uploaded and queued for ingestion." });
      invalidateProject();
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
      invalidateProject();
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
      invalidateProject();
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
      invalidateProject();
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
      void queryClient.invalidateQueries({ queryKey: ["navigation-summary"] });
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
          <Link href="/projects" className={buttonClasses({ variant: "outline", size: "sm" })}>
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to Projects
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
      subtitle={project ? `${project.slug} · ${project.status}` : undefined}
      breadcrumbs={[
        { label: "Projects", href: "/projects" },
        ...(workspaceQuery.data
          ? [{ label: workspaceQuery.data.name, href: `/workspaces/${workspaceQuery.data.id}` }]
          : []),
        { label: project?.name ?? "Project" },
      ]}
      actions={
        project ? (
          <Link
            href={`/workspaces/${project.workspace_id}`}
            className={buttonClasses({ variant: "outline", size: "sm" })}
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Workspace
          </Link>
        ) : null
      }
    >
      {projectQuery.isLoading || !project ? (
        <Skeleton className="h-96 w-full" />
      ) : (
        <div className="space-y-6">
          {feedback ? <StatusNotice tone={feedback.tone} message={feedback.text} /> : null}

          <div className="grid gap-6 lg:grid-cols-3">
            <div className="space-y-6 lg:col-span-2">
              <Card>
                <CardHeader>
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <CardTitle>Repository Ingestion</CardTitle>
                      <CardDescription>
                        Upload a ZIP archive (max 100 MB, 25,000 files) or connect a read-only GitHub snapshot. Source is never executed.
                      </CardDescription>
                    </div>
                    <div className="inline-flex rounded-[7px] border border-[#2C2D30] bg-[#070708] p-0.5" role="tablist">
                      <button
                        type="button"
                        role="tab"
                        aria-selected={ingestTab === "zip"}
                        onClick={() => setIngestTab("zip")}
                        className={`rounded-[5px] px-3 py-1.5 text-xs font-medium transition-colors ${
                          ingestTab === "zip"
                            ? "bg-[#28231A] text-[#EFC575]"
                            : "text-[#B0B3BC] hover:text-[#F5F4EF]"
                        }`}
                      >
                        ZIP Upload
                      </button>
                      <button
                        type="button"
                        role="tab"
                        aria-selected={ingestTab === "github"}
                        onClick={() => setIngestTab("github")}
                        className={`rounded-[5px] px-3 py-1.5 text-xs font-medium transition-colors ${
                          ingestTab === "github"
                            ? "bg-[#28231A] text-[#EFC575]"
                            : "text-[#B0B3BC] hover:text-[#F5F4EF]"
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
                        if (uploadZipMutation.isPending) return;
                        uploadZipMutation.mutate();
                      }}
                      className="space-y-4"
                    >
                      <div className="space-y-1.5">
                        <label htmlFor="zip-upload-input" className="text-xs font-medium text-[#F5F4EF]">
                          Repository ZIP archive (.zip)
                        </label>
                        <input
                          id="zip-upload-input"
                          type="file"
                          accept=".zip"
                          onChange={(e) => setZipFile(e.target.files?.[0] ?? null)}
                          className="block w-full rounded-[7px] border border-[#2C2D30] bg-[#0C0D0F] px-3 py-2 text-xs text-[#B0B3BC] file:mr-3 file:rounded-[5px] file:border-0 file:bg-[#1B1D21] file:px-3 file:py-1 file:text-xs file:font-medium file:text-[#F5F4EF]"
                          required
                        />
                      </div>
                      <div className="space-y-1.5">
                        <label htmlFor="repo-name-override" className="text-xs font-medium text-[#F5F4EF]">
                          Repository display name (optional)
                        </label>
                        <Input
                          id="repo-name-override"
                          placeholder="e.g. billing-service"
                          value={repoNameOverride}
                          onChange={(e) => setRepoNameOverride(e.target.value)}
                        />
                      </div>
                      <Button
                        type="submit"
                        disabled={!zipFile || uploadZipMutation.isPending}
                      >
                        <UploadCloud className="h-4 w-4" aria-hidden="true" />
                        {uploadZipMutation.isPending ? "Uploading..." : "Upload & Index ZIP"}
                      </Button>
                    </form>
                  ) : (
                    <div className="space-y-4">
                      <div className="space-y-1.5">
                        <label htmlFor="gh-url" className="text-xs font-medium text-[#F5F4EF]">
                          GitHub repository URL or owner/repo
                        </label>
                        <div className="flex gap-2">
                          <Input
                            id="gh-url"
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
                        <label htmlFor="gh-token" className="text-xs font-medium text-[#F5F4EF]">
                          Personal Access Token (optional, private repos only — never stored)
                        </label>
                        <Input
                          id="gh-token"
                          type="password"
                          autoComplete="off"
                          placeholder="github_pat_..."
                          value={githubToken}
                          onChange={(e) => setGithubToken(e.target.value)}
                        />
                      </div>

                      {inspectedGitHub ? (
                        <div className="space-y-3 rounded-[8px] border border-[#2C2D30] bg-[#0C0D0F] p-3 text-xs">
                          <div className="flex items-center justify-between">
                            <span className="font-medium text-[#F5F4EF]">
                              {inspectedGitHub.full_name}
                            </span>
                            <Badge tone={inspectedGitHub.is_private ? "warning" : "success"}>
                              {inspectedGitHub.is_private ? "Private" : "Public"}
                            </Badge>
                          </div>
                          <div className="space-y-1">
                            <label htmlFor="gh-branch" className="text-[#B0B3BC]">Branch</label>
                            <Select
                              id="gh-branch"
                              value={githubBranch}
                              onChange={(e) => setGithubBranch(e.target.value)}
                              className="w-full text-xs"
                            >
                              {inspectedGitHub.branches.map((b) => (
                                <option key={b.name} value={b.name}>
                                  {b.name}
                                </option>
                              ))}
                            </Select>
                          </div>
                        </div>
                      ) : null}

                      <Button
                        disabled={!githubUrl.trim() || connectGitHubMutation.isPending}
                        onClick={() => connectGitHubMutation.mutate()}
                      >
                        <GitBranch className="h-4 w-4" aria-hidden="true" />
                        {connectGitHubMutation.isPending ? "Connecting..." : "Connect & Ingest"}
                      </Button>
                    </div>
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Repositories &amp; Analysis Runs</CardTitle>
                  <CardDescription>
                    Indexed files, detected languages, frameworks, and per-stage progress.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  {repositories.length === 0 ? (
                    <p className="text-xs text-[#B0B3BC]">
                      No repositories ingested for this project yet.
                    </p>
                  ) : (
                    <div className="space-y-3">
                      {repositories.map((repo) => (
                        <div
                          key={repo.id}
                          className="flex flex-wrap items-center justify-between gap-3 rounded-[8px] border border-[#2C2D30] bg-[#0C0D0F] p-4"
                        >
                          <div className="min-w-0">
                            <div className="flex flex-wrap items-center gap-2">
                              <FolderGit2 className="h-4 w-4 text-[#EFC575]" aria-hidden="true" />
                              <span className="truncate font-medium text-[#F5F4EF]">{repo.name}</span>
                              <Badge tone={repo.source_type === "GITHUB" ? "gold" : "info"}>
                                {repo.source_type}
                              </Badge>
                              <Badge tone="neutral">{repo.default_branch}</Badge>
                            </div>
                            {repo.remote_url ? (
                              <p className="mt-1 truncate text-xs text-[#B0B3BC]">{repo.remote_url}</p>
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
                                <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                                Re-index
                              </Button>
                            ) : null}
                            <Link
                              href={`/repositories/${repo.id}`}
                              className={buttonClasses({ variant: "secondary", size: "sm" })}
                            >
                              Explorer
                              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                            </Link>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                  {runs.length > 0 ? (
                    <div className="space-y-3 border-t border-[#2C2D30] pt-4">
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-[#B0B3BC]">
                        Recent Analysis Runs
                      </p>
                      {runs.map((run) => {
                        const job = run.jobs[0];
                        return (
                          <div
                            key={run.id}
                            className="space-y-2.5 rounded-[8px] border border-[#2C2D30] bg-[#0C0D0F] p-3.5 text-xs"
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <div className="flex flex-wrap items-center gap-2">
                                <Badge
                                  tone={
                                    run.status === "COMPLETED"
                                      ? "success"
                                      : run.status === "FAILED"
                                        ? "error"
                                        : "info"
                                  }
                                >
                                  {run.status}
                                </Badge>
                                <span className="font-mono text-[11px] text-[#B0B3BC] tabular-nums">
                                  run {run.id.slice(0, 8)}
                                </span>
                                {job ? (
                                  <span className="text-[#B0B3BC] tabular-nums">
                                    {job.stage}: {job.progress_pct}%
                                  </span>
                                ) : null}
                              </div>
                              <span className="text-[#686B73] tabular-nums">
                                {new Date(run.created_at).toLocaleString()}
                              </span>
                            </div>

                            {run.status === "QUEUED" || run.status === "RUNNING" ? (
                              <div className="h-1.5 w-full overflow-hidden rounded-full bg-[#1B1D21]">
                                <div
                                  className="h-full bg-[#EFC575] transition-[width] duration-300"
                                  style={{ width: `${Math.max(8, job?.progress_pct ?? 10)}%` }}
                                />
                              </div>
                            ) : null}

                            {run.error_message ? (
                              <p className="text-[#FF8989]">{run.error_message}</p>
                            ) : null}

                            {run.status === "COMPLETED" ? (
                              <div className="flex flex-wrap gap-1.5 pt-1">
                                {[
                                  [`/analysis/${run.id}/dependencies`, "Dependencies"],
                                  [`/analysis/${run.id}/quality`, "Code Quality"],
                                  [`/analysis/${run.id}/security`, "Security"],
                                  [`/analysis/${run.id}/technical-debt`, "Tech Debt"],
                                  [`/analysis/${run.id}/architecture`, "Architecture"],
                                  [`/analysis/${run.id}/api`, "API Docs"],
                                  [`/analysis/${run.id}/database`, "DB Schema"],
                                  [`/analysis/${run.id}/copilot`, "AI Copilot"],
                                  [`/analysis/${run.id}/recommendations`, "Modernization"],
                                  [`/analysis/${run.id}/reports`, "Reports"],
                                  [`/projects/${projectId}/compare`, "Compare"],
                                ].map(([href, label]) => (
                                  <Link
                                    key={href}
                                    href={href!}
                                    className={buttonClasses({ variant: "outline", size: "sm" })}
                                  >
                                    {label}
                                  </Link>
                                ))}
                              </div>
                            ) : null}

                            {run.detected_languages.length > 0 ? (
                              <div className="flex flex-wrap gap-1.5 pt-1">
                                {run.detected_languages.map((dl) => (
                                  <Badge
                                    key={dl.id}
                                    tone={dl.support_tier === "FULL" ? "success" : "neutral"}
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
                    <History className="h-4 w-4 text-[#B0B3BC]" aria-hidden="true" />
                    <CardTitle>Project Audit History</CardTitle>
                  </div>
                  <CardDescription>
                    Recorded lifecycle actions from backend audit logs.
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  {historyQuery.isLoading ? (
                    <Skeleton className="h-20 w-full" />
                  ) : (historyQuery.data?.length ?? 0) === 0 ? (
                    <p className="text-xs text-[#686B73]">No events recorded yet.</p>
                  ) : (
                    <div className="max-h-64 divide-y divide-[#2C2D30] overflow-y-auto rounded-[8px] border border-[#2C2D30]">
                      {historyQuery.data?.map((ev) => (
                        <div
                          key={ev.id}
                          className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 text-xs"
                        >
                          <div className="min-w-0">
                            <span className="font-mono font-medium text-[#EFC575]">{ev.action}</span>
                            <span className="ml-2 break-all text-[#B0B3BC]">
                              {JSON.stringify(ev.details)}
                            </span>
                          </div>
                          <span className="shrink-0 text-[#686B73] tabular-nums">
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
                    <Badge tone={project.status === "ACTIVE" ? "success" : "warning"}>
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
                      <label htmlFor="proj-settings-name" className="text-xs text-[#B0B3BC]">
                        Project name
                      </label>
                      <Input
                        id="proj-settings-name"
                        value={name}
                        onChange={(e) => setName(e.target.value)}
                        disabled={!canEdit}
                        required
                      />
                    </div>
                    <div className="space-y-1">
                      <label htmlFor="proj-settings-desc" className="text-xs text-[#B0B3BC]">
                        Description
                      </label>
                      <Textarea
                        id="proj-settings-desc"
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
                      <Archive className="h-4 w-4" aria-hidden="true" />
                      {project.status === "ACTIVE" ? "Archive Project" : "Restore Project"}
                    </Button>
                  ) : null}
                </CardContent>
              </Card>

              <Card className="border-[#6C3238]">
                <CardHeader>
                  <CardTitle className="text-[#FF8989]">Danger Zone</CardTitle>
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
                    aria-label="Confirm project name for deletion"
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
                    <Trash2 className="h-4 w-4" aria-hidden="true" />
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
