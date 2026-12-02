"use client";

import * as React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, FolderGit2, Layers, ShieldCheck } from "lucide-react";
import { formatRoleLabel } from "@codemind/shared";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
  StatusNotice,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { useAuth } from "@/components/providers";
import { apiClient } from "@/lib/api";

export default function DashboardPage(): React.ReactElement {
  const { user } = useAuth();
  const {
    data: workspaces = [],
    isLoading,
    error,
  } = useQuery({
    queryKey: ["workspaces"],
    queryFn: () => apiClient.listWorkspaces(),
    enabled: Boolean(user),
  });

  const totalProjects = workspaces.reduce((sum, ws) => sum + ws.project_count, 0);
  const totalMemberships = workspaces.reduce((sum, ws) => sum + ws.member_count, 0);

  return (
    <AppShell
      title="Engineering Overview"
      subtitle="Workspaces, projects, and tenant security posture"
      actions={
        <Link href="/workspaces">
          <Button size="sm">Manage Workspaces</Button>
        </Link>
      }
    >
      <div className="space-y-6">
        {user && !user.is_verified ? (
          <StatusNotice
            tone="info"
            title="Email verification pending"
            message="Verify your email address using a verification token to complete account security setup."
          />
        ) : null}

        {error ? (
          <StatusNotice
            tone="error"
            title="Failed to load workspaces"
            message={error instanceof Error ? error.message : "Unknown error"}
          />
        ) : null}

        <div className="grid gap-4 sm:grid-cols-3">
          <Card>
            <CardHeader>
              <CardDescription>Workspaces</CardDescription>
              <CardTitle className="text-2xl">{isLoading ? "..." : workspaces.length}</CardTitle>
            </CardHeader>
          </Card>
          <Card>
            <CardHeader>
              <CardDescription>Total Projects</CardDescription>
              <CardTitle className="text-2xl">{isLoading ? "..." : totalProjects}</CardTitle>
            </CardHeader>
          </Card>
          <Card>
            <CardHeader>
              <CardDescription>Workspace Seats</CardDescription>
              <CardTitle className="text-2xl">{isLoading ? "..." : totalMemberships}</CardTitle>
            </CardHeader>
          </Card>
        </div>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Your Workspaces</CardTitle>
              <CardDescription>
                Select a workspace to manage projects, RBAC roles, and AI sharing policy.
              </CardDescription>
            </div>
            <Link href="/workspaces">
              <Button variant="outline" size="sm">
                View all
              </Button>
            </Link>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <p className="text-sm text-slate-400">Loading workspaces...</p>
            ) : workspaces.length === 0 ? (
              <EmptyState
                icon={<Layers className="h-5 w-5" />}
                title="No workspaces found"
                description="Create a workspace to organize software repositories and analysis runs."
                action={
                  <Link href="/workspaces">
                    <Button size="sm">Create Workspace</Button>
                  </Link>
                }
              />
            ) : (
              <div className="grid gap-3 md:grid-cols-2">
                {workspaces.map((ws) => (
                  <Link
                    key={ws.id}
                    href={`/workspaces/${ws.id}`}
                    className="group rounded-lg border border-slate-800 bg-slate-950/60 p-4 transition-colors hover:border-blue-500/40"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <h4 className="font-medium text-slate-100 group-hover:text-blue-300">
                          {ws.name}
                        </h4>
                        <p className="mt-1 line-clamp-2 text-xs text-slate-400">
                          {ws.description ?? "No description"}
                        </p>
                      </div>
                      <Badge tone="blue">{formatRoleLabel(ws.role)}</Badge>
                    </div>
                    <div className="mt-4 flex items-center justify-between text-xs text-slate-400">
                      <span className="flex items-center gap-1.5">
                        <FolderGit2 className="h-3.5 w-3.5" />
                        {ws.project_count} projects
                      </span>
                      <span className="flex items-center gap-1 text-blue-400">
                        Open <ArrowRight className="h-3 w-3" />
                      </span>
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-emerald-400" />
              <CardTitle>Phase 1 Foundation Active</CardTitle>
            </div>
            <CardDescription>
              Repository ingestion (ZIP &amp; GitHub), static AST analysis, Semgrep/OSV security
              scanning, and AI Copilot activate sequentially in Phases 2–6. No synthetic analysis
              data is displayed.
            </CardDescription>
          </CardHeader>
        </Card>
      </div>
    </AppShell>
  );
}
