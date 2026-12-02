"use client";

import * as React from "react";
import Link from "next/link";
import { useQueries, useQuery } from "@tanstack/react-query";
import { FolderGit2 } from "lucide-react";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, EmptyState } from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { apiClient } from "@/lib/api";

export default function ProjectsIndexPage(): React.ReactElement {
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

  const allProjects = workspaces.flatMap((ws, idx) =>
    (projectQueries[idx]?.data ?? []).map((project) => ({
      ...project,
      workspaceName: ws.name,
    }))
  );

  return (
    <AppShell
      title="Projects"
      subtitle="All repository projects across your authorized workspaces"
      actions={
        <Link href="/workspaces">
          <Button size="sm">Create in Workspace</Button>
        </Link>
      }
    >
      {workspacesQuery.isLoading ? (
        <p className="text-sm text-slate-400">Loading projects...</p>
      ) : allProjects.length === 0 ? (
        <EmptyState
          icon={<FolderGit2 className="h-5 w-5" />}
          title="No projects created yet"
          description="Open a workspace to create your first software project."
          action={
            <Link href="/workspaces">
              <Button size="sm">Open Workspaces</Button>
            </Link>
          }
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {allProjects.map((proj) => (
            <Card key={proj.id}>
              <CardHeader className="flex flex-row items-start justify-between gap-2">
                <div>
                  <CardTitle>{proj.name}</CardTitle>
                  <p className="mt-1 text-xs text-slate-400">
                    Workspace: {proj.workspaceName}
                  </p>
                </div>
                <Badge tone={proj.status === "ACTIVE" ? "green" : "amber"}>
                  {proj.status}
                </Badge>
              </CardHeader>
              <CardContent className="flex items-center justify-between gap-4">
                <p className="line-clamp-2 text-xs text-slate-400">
                  {proj.description ?? "No description provided."}
                </p>
                <Link href={`/projects/${proj.id}`}>
                  <Button variant="secondary" size="sm">
                    Open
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
