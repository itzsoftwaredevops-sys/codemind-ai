"use client";

import * as React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Search } from "lucide-react";
import {
  Badge,
  buttonClasses,
  Card,
  CardContent,
  EmptyState,
  Input,
  Select,
  Skeleton,
  StatusNotice,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { apiClient } from "@/lib/api";

export function ModuleRunPicker({
  title,
  subtitle,
  icon,
  emptyTitle,
  emptyDescription,
  actionLabel,
  hrefBuilder,
  mode = "run",
}: {
  title: string;
  subtitle: string;
  icon: React.ReactNode;
  emptyTitle: string;
  emptyDescription: string;
  actionLabel: string;
  hrefBuilder: (item: { runId: string; repositoryId: string; projectId: string }) => string;
  mode?: "run" | "project" | undefined;
}): React.ReactElement {
  const [search, setSearch] = React.useState("");
  const [workspaceFilter, setWorkspaceFilter] = React.useState("");

  const summaryQuery = useQuery({
    queryKey: ["navigation-summary"],
    queryFn: () => apiClient.getNavigationSummary(),
    staleTime: 15_000,
  });

  const data = summaryQuery.data;
  const workspaces = data?.workspaces ?? [];

  const filteredRuns = React.useMemo(() => {
    const q = search.trim().toLowerCase();
    return (data?.recent_runs ?? []).filter((r) => {
      if (r.status !== "COMPLETED") return false;
      if (workspaceFilter && r.workspace_id !== workspaceFilter) return false;
      if (!q) return true;
      return (
        r.project_name.toLowerCase().includes(q) ||
        r.repository_name.toLowerCase().includes(q) ||
        r.workspace_name.toLowerCase().includes(q) ||
        r.default_branch.toLowerCase().includes(q)
      );
    });
  }, [data?.recent_runs, search, workspaceFilter]);

  const filteredProjects = React.useMemo(() => {
    const q = search.trim().toLowerCase();
    return (data?.recent_projects ?? []).filter((p) => {
      if (workspaceFilter && p.workspace_id !== workspaceFilter) return false;
      if (!q) return true;
      return (
        p.name.toLowerCase().includes(q) ||
        p.workspace_name.toLowerCase().includes(q)
      );
    });
  }, [data?.recent_projects, search, workspaceFilter]);

  return (
    <AppShell title={title} subtitle={subtitle}>
      <div className="space-y-5">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative min-w-[220px] flex-1">
            <Search
              className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[#686B73]"
              aria-hidden="true"
            />
            <Input
              className="pl-9"
              placeholder={
                mode === "project"
                  ? "Search projects or workspaces..."
                  : "Search repository, project, or branch..."
              }
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          {workspaces.length > 1 ? (
            <Select
              aria-label="Filter by workspace"
              value={workspaceFilter}
              onChange={(e) => setWorkspaceFilter(e.target.value)}
            >
              <option value="">All workspaces</option>
              {workspaces.map((ws) => (
                <option key={ws.id} value={ws.id}>
                  {ws.name}
                </option>
              ))}
            </Select>
          ) : null}
        </div>

        {summaryQuery.isLoading ? (
          <div className="grid gap-3 md:grid-cols-2">
            {[1, 2, 3, 4].map((n) => (
              <Skeleton key={n} className="h-24 w-full" />
            ))}
          </div>
        ) : summaryQuery.error ? (
          <StatusNotice
            tone="error"
            title="Could not load scoped repositories"
            message={
              summaryQuery.error instanceof Error
                ? summaryQuery.error.message
                : "Please retry in a moment."
            }
            action={
              <button
                type="button"
                onClick={() => void summaryQuery.refetch()}
                className={buttonClasses({ variant: "outline", size: "sm" })}
              >
                Retry
              </button>
            }
          />
        ) : mode === "project" ? (
          filteredProjects.length === 0 ? (
            <EmptyState
              icon={icon}
              title={emptyTitle}
              description={emptyDescription}
              action={
                <Link
                  href="/workspaces"
                  className={buttonClasses({ variant: "primary", size: "sm" })}
                >
                  Open Workspaces
                </Link>
              }
            />
          ) : (
            <div className="grid gap-3 md:grid-cols-2">
              {filteredProjects.map((p) => (
                <Card key={p.id} className="transition-colors hover:border-[#686B73]">
                  <CardContent className="flex flex-wrap items-center justify-between gap-4 p-4">
                    <div className="min-w-0 space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="truncate font-semibold text-[#F5F4EF]">{p.name}</span>
                        <Badge tone={p.status === "ACTIVE" ? "success" : "warning"}>
                          {p.status}
                        </Badge>
                      </div>
                      <p className="text-xs text-[#B0B3BC]">
                        {p.workspace_name} · {p.repository_count} repo(s) ·{" "}
                        {p.completed_runs_count} completed run(s)
                      </p>
                    </div>
                    <Link
                      href={`/projects/${p.id}`}
                      className={buttonClasses({ variant: "secondary", size: "sm" })}
                    >
                      {actionLabel}
                      <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                    </Link>
                  </CardContent>
                </Card>
              ))}
            </div>
          )
        ) : filteredRuns.length === 0 ? (
          <EmptyState
            icon={icon}
            title={emptyTitle}
            description={emptyDescription}
            action={
              <Link
                href="/projects"
                className={buttonClasses({ variant: "primary", size: "sm" })}
              >
                Go to Projects
              </Link>
            }
          />
        ) : (
          <div className="grid gap-3 md:grid-cols-2">
            {filteredRuns.map((run) => (
              <Card key={run.id} className="transition-colors hover:border-[#686B73]">
                <CardContent className="flex flex-wrap items-center justify-between gap-4 p-4">
                  <div className="min-w-0 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="truncate font-semibold text-[#F5F4EF]">
                        {run.repository_name}
                      </span>
                      <Badge tone="success">COMPLETED</Badge>
                    </div>
                    <p className="text-xs text-[#B0B3BC]">
                      {run.project_name} · {run.workspace_name}
                    </p>
                    <p className="font-mono text-[11px] text-[#686B73] tabular-nums">
                      {run.source_type} · {run.default_branch} · run {run.id.slice(0, 8)} ·{" "}
                      {new Date(run.created_at).toLocaleString()}
                    </p>
                  </div>
                  <Link
                    href={hrefBuilder({
                      runId: run.id,
                      repositoryId: run.repository_id,
                      projectId: run.project_id,
                    })}
                    className={buttonClasses({ variant: "secondary", size: "sm" })}
                  >
                    {actionLabel}
                    <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                  </Link>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
