"use client";

import * as React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowRight,
  FolderGit2,
  GitBranch,
  Layers,
  UploadCloud,
} from "lucide-react";
import { formatRoleLabel } from "@codemind/shared";
import {
  Badge,
  buttonClasses,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
  Skeleton,
  StatusNotice,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { useAuth } from "@/components/providers";
import { apiClient } from "@/lib/api";

export default function DashboardPage(): React.ReactElement {
  const { user } = useAuth();
  const summaryQuery = useQuery({
    queryKey: ["navigation-summary"],
    queryFn: () => apiClient.getNavigationSummary(),
    enabled: Boolean(user),
    staleTime: 15_000,
  });

  const data = summaryQuery.data;
  const workspaces = data?.workspaces ?? [];
  const projects = data?.recent_projects ?? [];
  const runs = data?.recent_runs ?? [];
  const failedRuns = runs.filter((r) => r.status === "FAILED");
  const isNewAccount = !summaryQuery.isLoading && projects.length === 0 && runs.length === 0;

  return (
    <AppShell
      title="Overview"
      subtitle="Continue recent repository work or start a new static analysis"
      actions={
        <Link
          href="/workspaces"
          className={buttonClasses({ variant: "primary", size: "sm" })}
        >
          Manage Workspaces
        </Link>
      }
    >
      <div className="space-y-6">
        {user && !user.is_verified ? (
          <StatusNotice
            tone="warning"
            title="Email verification pending"
            message="Confirm your verification token to complete account security setup."
            action={
              <Link
                href="/verify-email"
                className={buttonClasses({ variant: "outline", size: "sm" })}
              >
                Verify email
              </Link>
            }
          />
        ) : null}

        {summaryQuery.error ? (
          <StatusNotice
            tone="error"
            title="Failed to load workspace overview"
            message={
              summaryQuery.error instanceof Error
                ? summaryQuery.error.message
                : "Unable to load summary."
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
        ) : null}

        {isNewAccount ? (
          <Card>
            <CardHeader>
              <CardTitle>Start your first repository analysis</CardTitle>
              <CardDescription>
                Follow three steps to inspect architecture, dependencies, security posture, and
                grounded recommendations. Submitted code is never executed.
              </CardDescription>
            </CardHeader>
            <CardContent className="grid gap-4 md:grid-cols-3">
              <div className="rounded-[8px] border border-[#2C2D30] bg-[#0C0D0F] p-4 space-y-2">
                <span className="font-mono text-xs text-[#EFC575]">01</span>
                <h4 className="text-sm font-semibold text-[#F5F4EF]">Select a workspace</h4>
                <p className="text-xs text-[#B0B3BC]">
                  Your personal workspace is ready ({workspaces[0]?.name ?? "Workspace"}).
                </p>
                <Link
                  href={workspaces[0] ? `/workspaces/${workspaces[0].id}` : "/workspaces"}
                  className={buttonClasses({ variant: "secondary", size: "sm", className: "mt-2" })}
                >
                  Open workspace
                  <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                </Link>
              </div>
              <div className="rounded-[8px] border border-[#2C2D30] bg-[#0C0D0F] p-4 space-y-2">
                <span className="font-mono text-xs text-[#EFC575]">02</span>
                <h4 className="text-sm font-semibold text-[#F5F4EF]">Create a project</h4>
                <p className="text-xs text-[#B0B3BC]">
                  Group repository snapshots, analyses, comparisons, and reports cleanly.
                </p>
              </div>
              <div className="rounded-[8px] border border-[#2C2D30] bg-[#0C0D0F] p-4 space-y-2">
                <span className="font-mono text-xs text-[#EFC575]">03</span>
                <h4 className="text-sm font-semibold text-[#F5F4EF]">Import ZIP or GitHub</h4>
                <p className="text-xs text-[#B0B3BC]">
                  Upload a repository archive to generate architecture, quality, and security views.
                </p>
                <span className="inline-flex items-center gap-1 pt-1 text-[11px] text-[#B0B3BC]">
                  <UploadCloud className="h-3.5 w-3.5 text-[#EFC575]" aria-hidden="true" />
                  JS · TS · Python full AST support
                </span>
              </div>
            </CardContent>
          </Card>
        ) : null}

        {failedRuns.length > 0 ? (
          <StatusNotice
            tone="error"
            title={`${failedRuns.length} analysis run(s) need attention`}
            message={`${failedRuns[0]!.repository_name}: ${
              failedRuns[0]!.error_message ?? "Stage failed during ingestion."
            }`}
            action={
              <Link
                href={`/projects/${failedRuns[0]!.project_id}`}
                className={buttonClasses({ variant: "outline", size: "sm" })}
              >
                Inspect project
              </Link>
            }
          />
        ) : null}

        {summaryQuery.isLoading ? (
          <div className="grid gap-4 lg:grid-cols-3">
            <Skeleton className="h-44 lg:col-span-2" />
            <Skeleton className="h-44" />
          </div>
        ) : (
          <div className="grid gap-6 lg:grid-cols-12">
            {/* Recent Runs & Continue Work */}
            <Card className="lg:col-span-8">
              <CardHeader className="flex flex-row items-center justify-between gap-4">
                <div>
                  <CardTitle>Recent Repositories &amp; Runs</CardTitle>
                  <CardDescription>
                    Jump directly into completed architecture maps, security findings, or reports.
                  </CardDescription>
                </div>
                <Link
                  href="/projects"
                  className={buttonClasses({ variant: "outline", size: "sm" })}
                >
                  All projects
                </Link>
              </CardHeader>
              <CardContent>
                {runs.length === 0 ? (
                  <EmptyState
                    icon={<GitBranch className="h-5 w-5" />}
                    title="No analysis runs yet"
                    description="Upload a ZIP archive or connect a GitHub repository inside a project to populate engineering intelligence views."
                    action={
                      <Link
                        href={workspaces[0] ? `/workspaces/${workspaces[0].id}` : "/workspaces"}
                        className={buttonClasses({ variant: "primary", size: "sm" })}
                      >
                        Go to Workspace
                      </Link>
                    }
                  />
                ) : (
                  <div className="divide-y divide-[#2C2D30] rounded-[8px] border border-[#2C2D30]">
                    {runs.slice(0, 8).map((run) => (
                      <div
                        key={run.id}
                        className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 text-xs transition-colors hover:bg-[#1B1D21]/50"
                      >
                        <div className="min-w-0 space-y-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="truncate text-sm font-medium text-[#F5F4EF]">
                              {run.repository_name}
                            </span>
                            <Badge
                              tone={
                                run.status === "COMPLETED"
                                  ? "success"
                                  : run.status === "FAILED"
                                    ? "error"
                                    : "info"
                              }
                            >
                              {run.status === "FAILED" ? (
                                <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                              ) : null}
                              {run.status}
                            </Badge>
                          </div>
                          <p className="text-[#B0B3BC]">
                            {run.project_name} · {run.workspace_name} ·{" "}
                            <span className="font-mono text-[11px] tabular-nums">
                              {run.default_branch} · {run.id.slice(0, 8)}
                            </span>
                          </p>
                        </div>
                        <div className="flex flex-wrap items-center gap-2">
                          {run.status === "COMPLETED" ? (
                            <>
                              <Link
                                href={`/analysis/${run.id}/architecture`}
                                className={buttonClasses({ variant: "secondary", size: "sm" })}
                              >
                                Architecture
                              </Link>
                              <Link
                                href={`/analysis/${run.id}/security`}
                                className={buttonClasses({ variant: "outline", size: "sm" })}
                              >
                                Security
                              </Link>
                              <Link
                                href={`/repositories/${run.repository_id}`}
                                className={buttonClasses({ variant: "ghost", size: "sm" })}
                              >
                                Explorer
                              </Link>
                            </>
                          ) : (
                            <Link
                              href={`/projects/${run.project_id}`}
                              className={buttonClasses({ variant: "outline", size: "sm" })}
                            >
                              Open project
                            </Link>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Right Rail: Workspaces */}
            <Card className="lg:col-span-4">
              <CardHeader className="flex flex-row items-center justify-between gap-2">
                <div>
                  <CardTitle>Workspaces</CardTitle>
                  <CardDescription>{workspaces.length} accessible</CardDescription>
                </div>
                <Link
                  href="/workspaces"
                  className={buttonClasses({ variant: "ghost", size: "sm" })}
                >
                  View all
                </Link>
              </CardHeader>
              <CardContent className="space-y-2.5">
                {workspaces.length === 0 ? (
                  <EmptyState
                    icon={<Layers className="h-5 w-5" />}
                    title="No workspaces"
                    description="Create a workspace to organize projects."
                    action={
                      <Link
                        href="/workspaces"
                        className={buttonClasses({ variant: "primary", size: "sm" })}
                      >
                        Create Workspace
                      </Link>
                    }
                  />
                ) : (
                  workspaces.map((ws) => (
                    <Link
                      key={ws.id}
                      href={`/workspaces/${ws.id}`}
                      className="group block rounded-[8px] border border-[#2C2D30] bg-[#0C0D0F] p-3.5 transition-colors hover:border-[#686B73]"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <span className="truncate text-sm font-medium text-[#F5F4EF] group-hover:text-[#EFC575]">
                          {ws.name}
                        </span>
                        <Badge tone="gold">{formatRoleLabel(ws.role)}</Badge>
                      </div>
                      <div className="mt-2.5 flex items-center justify-between text-xs text-[#B0B3BC] tabular-nums">
                        <span className="inline-flex items-center gap-1.5">
                          <FolderGit2 className="h-3.5 w-3.5 text-[#686B73]" aria-hidden="true" />
                          {ws.project_count} project(s)
                        </span>
                        <span className="inline-flex items-center gap-1 text-[#EFC575]">
                          Open <ArrowRight className="h-3 w-3" aria-hidden="true" />
                        </span>
                      </div>
                    </Link>
                  ))
                )}
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </AppShell>
  );
}
