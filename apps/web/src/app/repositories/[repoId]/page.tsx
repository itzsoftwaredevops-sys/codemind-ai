"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, FileCode2, FileText, Search } from "lucide-react";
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
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { ApiClientError, apiClient } from "@/lib/api";

export default function RepositoryExplorerPage(): React.ReactElement {
  const params = useParams<{ repoId: string }>();
  const repoId = params.repoId;
  const [search, setSearch] = React.useState("");
  const [languageFilter, setLanguageFilter] = React.useState("");
  const [selectedFileId, setSelectedFileId] = React.useState<string | null>(null);

  const repoQuery = useQuery({
    queryKey: ["repository", repoId],
    queryFn: () => apiClient.getRepository(repoId),
    retry: false,
  });

  const repo = repoQuery.data;

  const runsQuery = useQuery({
    queryKey: ["project-runs", repo?.project_id],
    queryFn: () => apiClient.listProjectAnalysisRuns(repo!.project_id),
    enabled: Boolean(repo?.project_id),
  });

  const latestCompletedRun = (runsQuery.data ?? []).find(
    (r) => r.repository_id === repoId && r.status === "COMPLETED"
  );

  const treeQuery = useQuery({
    queryKey: ["repo-tree", repoId, search, languageFilter],
    queryFn: () =>
      apiClient.getRepositoryTree(repoId, {
        search: search || undefined,
        language: languageFilter || undefined,
      }),
    enabled: Boolean(repo),
  });

  const fileContentQuery = useQuery({
    queryKey: ["repo-file-content", repoId, selectedFileId],
    queryFn: () => apiClient.getRepositoryFileContent(repoId, selectedFileId!),
    enabled: Boolean(selectedFileId),
    retry: false,
  });

  if (repoQuery.error) {
    const err = repoQuery.error;
    return (
      <AppShell title="Repository Explorer">
        <div className="space-y-4">
          <StatusNotice
            tone="error"
            title={err instanceof ApiClientError && err.status === 403 ? "Access Denied" : "Error"}
            message={err instanceof Error ? err.message : "Could not load repository."}
          />
          <Link href="/explorer">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-4 w-4" />
              Back to Explorer
            </Button>
          </Link>
        </div>
      </AppShell>
    );
  }

  const files = treeQuery.data ?? [];
  const availableLanguages = Array.from(
    new Set((latestCompletedRun?.detected_languages ?? []).map((l) => l.language))
  );
  const manifests = Array.isArray(latestCompletedRun?.coverage_summary?.manifests)
    ? (latestCompletedRun?.coverage_summary?.manifests as string[])
    : [];

  return (
    <AppShell
      title={repo?.name ?? "Repository Explorer"}
      subtitle={
        repo
          ? `${repo.source_type} · Branch: ${repo.default_branch}`
          : "Loading repository metadata..."
      }
      actions={
        <div className="flex items-center gap-2">
          {latestCompletedRun ? (
            <>
              <Link href={`/analysis/${latestCompletedRun.id}/dependencies`}>
                <Button variant="secondary" size="sm">
                  Dependencies
                </Button>
              </Link>
              <Link href={`/analysis/${latestCompletedRun.id}/quality`}>
                <Button variant="secondary" size="sm">
                  Code Quality
                </Button>
              </Link>
              <Link href={`/analysis/${latestCompletedRun.id}/security`}>
                <Button variant="secondary" size="sm">
                  Security
                </Button>
              </Link>
              <Link href={`/analysis/${latestCompletedRun.id}/technical-debt`}>
                <Button variant="secondary" size="sm">
                  Tech Debt
                </Button>
              </Link>
              <Link href={`/analysis/${latestCompletedRun.id}/architecture`}>
                <Button variant="secondary" size="sm">
                  Architecture
                </Button>
              </Link>
              <Link href={`/analysis/${latestCompletedRun.id}/api`}>
                <Button variant="secondary" size="sm">
                  API Docs
                </Button>
              </Link>
              <Link href={`/analysis/${latestCompletedRun.id}/database`}>
                <Button variant="secondary" size="sm">
                  DB Schema
                </Button>
              </Link>
              <Link href={`/analysis/${latestCompletedRun.id}/copilot`}>
                <Button variant="secondary" size="sm">
                  AI Copilot
                </Button>
              </Link>
              <Link href={`/analysis/${latestCompletedRun.id}/recommendations`}>
                <Button variant="secondary" size="sm">
                  Modernization
                </Button>
              </Link>
              <Link href={`/analysis/${latestCompletedRun.id}/reports`}>
                <Button variant="secondary" size="sm">
                  Reports
                </Button>
              </Link>
            </>
          ) : null}
          {repo ? (
            <Link href={`/projects/${repo.project_id}`}>
              <Button variant="outline" size="sm">
                <ArrowLeft className="h-4 w-4" />
                Project
              </Button>
            </Link>
          ) : null}
        </div>
      }
    >
      <div className="space-y-6">
        {latestCompletedRun ? (
          <Card>
            <CardHeader>
              <CardTitle>Language &amp; Manifest Coverage</CardTitle>
              <CardDescription>
                Measured file counts and framework detections from the latest completed ingestion
                run.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex flex-wrap gap-2">
                {latestCompletedRun.detected_languages.map((dl) => (
                  <Badge key={dl.id} tone={dl.support_tier === "FULL" ? "blue" : "neutral"}>
                    {dl.language}: {dl.file_count} files · {dl.line_count} lines ({dl.support_tier})
                    {dl.frameworks.length > 0 ? ` · ${dl.frameworks.join(", ")}` : ""}
                  </Badge>
                ))}
              </div>
              {manifests.length > 0 ? (
                <div className="text-xs text-slate-400">
                  <span className="font-medium text-slate-300">Discovered manifests:</span>{" "}
                  {manifests.join(", ")}
                </div>
              ) : null}
            </CardContent>
          </Card>
        ) : null}

        <div className="grid gap-6 lg:grid-cols-12">
          <Card className="lg:col-span-5">
            <CardHeader>
              <CardTitle>Indexed Files ({files.length})</CardTitle>
              <div className="flex flex-wrap gap-2 pt-2">
                <div className="relative flex-1">
                  <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-slate-500" />
                  <Input
                    className="pl-8 text-xs"
                    placeholder="Filter by file path..."
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                  />
                </div>
                <select
                  value={languageFilter}
                  onChange={(e) => setLanguageFilter(e.target.value)}
                  className="h-9 rounded-md border border-slate-700 bg-slate-950 px-2.5 text-xs text-slate-200"
                >
                  <option value="">All languages</option>
                  {availableLanguages.map((lang) => (
                    <option key={lang} value={lang}>
                      {lang}
                    </option>
                  ))}
                </select>
              </div>
            </CardHeader>
            <CardContent>
              {treeQuery.isLoading ? (
                <p className="text-xs text-slate-400">Loading file tree...</p>
              ) : files.length === 0 ? (
                <p className="text-xs text-slate-500">No indexed files match this filter.</p>
              ) : (
                <div className="max-h-[540px] divide-y divide-slate-800/80 overflow-y-auto rounded-md border border-slate-800">
                  {files.map((file) => {
                    const active = selectedFileId === file.id;
                    return (
                      <button
                        key={file.id}
                        type="button"
                        onClick={() => setSelectedFileId(file.id)}
                        className={`flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-xs transition-colors ${
                          active
                            ? "bg-blue-600/20 text-blue-200"
                            : "text-slate-300 hover:bg-slate-800/60"
                        }`}
                      >
                        <span className="flex min-w-0 items-center gap-2">
                          <FileCode2 className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                          <span className="truncate font-mono">{file.path}</span>
                        </span>
                        <span className="flex shrink-0 items-center gap-1.5">
                          {file.is_manifest ? <Badge tone="violet">Manifest</Badge> : null}
                          {file.language ? <Badge tone="neutral">{file.language}</Badge> : null}
                        </span>
                      </button>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>

          <Card className="lg:col-span-7">
            <CardHeader>
              <div className="flex items-center justify-between gap-2">
                <CardTitle className="flex items-center gap-2 font-mono text-sm">
                  <FileText className="h-4 w-4 text-blue-400" />
                  {fileContentQuery.data?.file.path ?? "Select a file to inspect"}
                </CardTitle>
                {fileContentQuery.data ? (
                  <Badge tone="neutral">
                    {fileContentQuery.data.file.line_count} lines ·{" "}
                    {fileContentQuery.data.file.size_bytes} bytes
                  </Badge>
                ) : null}
              </div>
              {fileContentQuery.data ? (
                <CardDescription className="font-mono text-[11px]">
                  SHA-256: {fileContentQuery.data.file.sha256}
                </CardDescription>
              ) : null}
            </CardHeader>
            <CardContent>
              {!selectedFileId ? (
                <div className="rounded-md border border-dashed border-slate-800 p-8 text-center text-xs text-slate-500">
                  Choose any indexed source or manifest file from the left tree to inspect its
                  contents.
                </div>
              ) : fileContentQuery.isLoading ? (
                <p className="text-xs text-slate-400">Loading file contents...</p>
              ) : fileContentQuery.error ? (
                <StatusNotice
                  tone="info"
                  message={
                    fileContentQuery.error instanceof Error
                      ? fileContentQuery.error.message
                      : "Cannot preview selected file."
                  }
                />
              ) : fileContentQuery.data ? (
                <div className="space-y-2">
                  {fileContentQuery.data.truncated ? (
                    <StatusNotice
                      tone="info"
                      message="Preview truncated at 512 KB."
                    />
                  ) : null}
                  <pre className="max-h-[540px] overflow-auto rounded-md border border-slate-800 bg-slate-950 p-4 font-mono text-xs leading-relaxed text-slate-200">
                    {fileContentQuery.data.content}
                  </pre>
                </div>
              ) : null}
            </CardContent>
          </Card>
        </div>
      </div>
    </AppShell>
  );
}
