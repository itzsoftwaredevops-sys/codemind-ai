"use client";

import * as React from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, Layers, Plus } from "lucide-react";
import { WorkspaceCreateInputSchema, formatRoleLabel } from "@codemind/shared";
import {
  Badge,
  Button,
  buttonClasses,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
  Input,
  Skeleton,
  StatusNotice,
  Textarea,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { ApiClientError, apiClient } from "@/lib/api";

export default function WorkspacesPage(): React.ReactElement {
  const queryClient = useQueryClient();
  const [name, setName] = React.useState("");
  const [description, setDescription] = React.useState("");
  const [formError, setFormError] = React.useState<string | null>(null);

  const { data: workspaces = [], isLoading, error } = useQuery({
    queryKey: ["workspaces"],
    queryFn: () => apiClient.listWorkspaces(),
  });

  const createMutation = useMutation({
    mutationFn: (payload: { name: string; description?: string | undefined }) =>
      apiClient.createWorkspace(payload),
    onSuccess: () => {
      setName("");
      setDescription("");
      setFormError(null);
      void queryClient.invalidateQueries({ queryKey: ["workspaces"] });
      void queryClient.invalidateQueries({ queryKey: ["navigation-summary"] });
    },
    onError: (err) => {
      setFormError(err instanceof ApiClientError ? err.message : "Failed to create workspace.");
    },
  });

  function handleCreate(e: React.FormEvent): void {
    e.preventDefault();
    setFormError(null);
    const parsed = WorkspaceCreateInputSchema.safeParse({
      name,
      description: description || undefined,
    });
    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? "Invalid workspace name");
      return;
    }
    createMutation.mutate(parsed.data);
  }

  return (
    <AppShell
      title="Workspaces"
      subtitle="Tenant boundaries, team memberships, and AI sharing governance"
    >
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <CardHeader>
            <CardTitle>New Workspace</CardTitle>
            <CardDescription>
              Create an isolated workspace for an organization or engineering team.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleCreate} className="space-y-4">
              {formError ? <StatusNotice tone="error" message={formError} /> : null}
              <div className="space-y-1.5">
                <label htmlFor="ws-name" className="text-xs font-medium text-[#F5F4EF]">
                  Workspace name
                </label>
                <Input
                  id="ws-name"
                  placeholder="Platform Architecture"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                />
              </div>
              <div className="space-y-1.5">
                <label htmlFor="ws-desc" className="text-xs font-medium text-[#F5F4EF]">
                  Description (optional)
                </label>
                <Textarea
                  id="ws-desc"
                  placeholder="Core backend services and modernization targets"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                />
              </div>
              <Button type="submit" className="w-full" disabled={createMutation.isPending}>
                <Plus className="h-4 w-4" aria-hidden="true" />
                {createMutation.isPending ? "Creating..." : "Create Workspace"}
              </Button>
            </form>
          </CardContent>
        </Card>

        <div className="space-y-3 lg:col-span-2">
          {error ? (
            <StatusNotice
              tone="error"
              message={error instanceof Error ? error.message : "Failed to load workspaces."}
            />
          ) : null}

          {isLoading ? (
            <div className="space-y-3">
              <Skeleton className="h-24 w-full" />
              <Skeleton className="h-24 w-full" />
            </div>
          ) : workspaces.length === 0 ? (
            <EmptyState
              icon={<Layers className="h-5 w-5" />}
              title="No workspaces yet"
              description="Create your first workspace on the left to start organizing projects."
            />
          ) : (
            workspaces.map((ws) => (
              <Card key={ws.id} className="transition-colors hover:border-[#686B73]">
                <CardContent className="flex flex-wrap items-center justify-between gap-4 p-5">
                  <div className="min-w-0 space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="font-semibold text-[#F5F4EF]">{ws.name}</h3>
                      <Badge tone="gold">{formatRoleLabel(ws.role)}</Badge>
                      <Badge tone={ws.ai_sharing_enabled ? "warning" : "success"}>
                        {ws.ai_sharing_enabled ? "External AI Opt-In" : "Local Only"}
                      </Badge>
                    </div>
                    <p className="text-xs text-[#B0B3BC] tabular-nums">
                      {ws.description ?? "No description provided."} · {ws.project_count} project(s)
                      · {ws.member_count} member(s)
                    </p>
                  </div>
                  <Link
                    href={`/workspaces/${ws.id}`}
                    className={buttonClasses({ variant: "secondary", size: "sm" })}
                  >
                    Open Workspace
                    <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                  </Link>
                </CardContent>
              </Card>
            ))
          )}
        </div>
      </div>
    </AppShell>
  );
}
