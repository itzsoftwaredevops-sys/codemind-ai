"use client";

import * as React from "react";
import Link from "next/link";
import { useQueries, useQuery } from "@tanstack/react-query";
import { ArrowRight, Code2, FolderGit2, GitBranch } from "lucide-react";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, EmptyState } from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { apiClient } from "@/lib/api";

export default function ExplorerDirectoryPage(): React.ReactElement {
  const workspacesQuery = useQuery({
    queryKey: ["workspaces"],
    queryFn: () => apiClient.listWorkspaces(),
  });
  const workspaces = workspacesQuery.data ?? [];

  const projectQueries = useQueries({
    queries: workspaces.map((ws) => ({
      queryKey: ["projects", ws.id],
      queryFn: () => apiClient.listProjects(ws.id),
      enabled: workspaces.length > 0,
    })),
  });

  const projects = projectQueries.flatMap((q) => q.data ?? []);

  const repoQueries = useQueries({
    queries: projects.map((p) => ({
      queryKey: ["project-repos", p.id],
      queryFn: () => apiClient.listProjectRepositories(p.id),
      enabled: projects.length > 0,
    })),
  });

  const repositories = projects.flatMap((p, idx) =>
    (repoQueries[idx]?.data ?? []).map((repo) => ({
      ...repo,
      projectName: p.name,
    }))
  );

  return (
    <AppShell
      title="Repository Explorer"
      subtitle="Browse ingested ZIP snapshots and connected GitHub repositories"
      actions={
        <Link href="/projects">
          <Button size="sm">Open Projects</Button>
        </Link>
      }
    >
      {workspacesQuery.isLoading ? (
        <p className="text-sm text-slate-400">Loading repositories...</p>
      ) : repositories.length === 0 ? (
        <EmptyState
          icon={<Code2 className="h-5 w-5" />}
          title="No ingested repositories yet"
          description="Open any project and upload a ZIP archive or connect a GitHub repository to explore source files."
          action={
            <Link href="/projects">
              <Button size="sm">Go to Projects</Button>
            </Link>
          }
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {repositories.map((repo) => (
            <Card key={repo.id}>
              <CardHeader className="flex flex-row items-start justify-between gap-2">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <FolderGit2 className="h-4 w-4 text-blue-400" />
                    {repo.name}
                  </CardTitle>
                  <p className="mt-1 text-xs text-slate-400">Project: {repo.projectName}</p>
                </div>
                <Badge tone={repo.source_type === "GITHUB" ? "violet" : "blue"}>
                  {repo.source_type}
                </Badge>
              </CardHeader>
              <CardContent className="flex items-center justify-between gap-3">
                <span className="flex items-center gap-1.5 text-xs text-slate-400">
                  <GitBranch className="h-3.5 w-3.5" />
                  {repo.default_branch}
                </span>
                <Link href={`/repositories/${repo.id}`}>
                  <Button variant="secondary" size="sm">
                    Explore Files
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Button>
                </Link>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </AppShell>
  );
}
