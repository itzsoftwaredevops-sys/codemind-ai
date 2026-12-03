"use client";

import * as React from "react";
import Link from "next/link";
import { useQueries, useQuery } from "@tanstack/react-query";
import { ArrowRight, GitBranch } from "lucide-react";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, EmptyState } from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { apiClient } from "@/lib/api";

export default function ApiIntelligenceDirectoryPage(): React.ReactElement {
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

  const runQueries = useQueries({
    queries: projects.map((p) => ({
      queryKey: ["project-runs", p.id],
      queryFn: () => apiClient.listProjectAnalysisRuns(p.id),
      enabled: projects.length > 0,
    })),
  });

  const completedRuns = projects.flatMap((p, idx) =>
    (runQueries[idx]?.data ?? [])
      .filter((r) => r.status === "COMPLETED")
      .map((r) => ({ ...r, projectName: p.name }))
  );

  return (
    <AppShell
      title="API Intelligence"
      subtitle="Select a completed analysis run to explore discovered routes, confidence scores, and export OpenAPI or Markdown docs"
    >
      {completedRuns.length === 0 ? (
        <EmptyState
          icon={<GitBranch className="h-5 w-5" />}
          title="No completed API extractions yet"
          description="Upload or connect a repository in a project to discover FastAPI, Flask, Django, Express, NestJS, and Next.js endpoints."
          action={
            <Link href="/projects">
              <Button size="sm">Go to Projects</Button>
            </Link>
          }
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {completedRuns.map((run) => (
            <Card key={run.id}>
              <CardHeader className="flex flex-row items-center justify-between">
                <div>
                  <CardTitle>{run.projectName}</CardTitle>
                  <p className="mt-1 text-xs text-slate-400">
                    {new Date(run.created_at).toLocaleString()}
                  </p>
                </div>
                <Badge tone="green">COMPLETED</Badge>
              </CardHeader>
              <CardContent className="flex justify-end">
                <Link href={`/analysis/${run.id}/api`}>
                  <Button variant="secondary" size="sm">
                    Open API Endpoints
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
