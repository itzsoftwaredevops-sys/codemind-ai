"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, GitCommit, Network, Package } from "lucide-react";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  StatusNotice,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { ApiClientError, apiClient } from "@/lib/api";

export default function RunDependenciesPage(): React.ReactElement {
  const params = useParams<{ runId: string }>();
  const runId = params.runId;

  const runQuery = useQuery({
    queryKey: ["analysis-run", runId],
    queryFn: () => apiClient.getAnalysisRun(runId),
    retry: false,
  });

  const depsQuery = useQuery({
    queryKey: ["run-dependencies", runId],
    queryFn: () => apiClient.getRunDependencies(runId),
    retry: false,
  });

  if (depsQuery.error) {
    const err = depsQuery.error;
    return (
      <AppShell title="Dependency Intelligence">
        <div className="space-y-4">
          <StatusNotice
            tone="error"
            title={err instanceof ApiClientError && err.status === 403 ? "Access Denied" : "Error"}
            message={err instanceof Error ? err.message : "Unable to load dependency analysis."}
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

  const data = depsQuery.data;
  const nodeById = new Map((data?.nodes ?? []).map((n) => [n.id, n]));

  return (
    <AppShell
      title="Dependency Intelligence"
      subtitle={`Analysis Run ${runId.slice(0, 8)} — Measured imports, cycles, and manifest packages`}
      actions={
        <div className="flex items-center gap-2">
          <Link href={`/analysis/${runId}/quality`}>
            <Button variant="secondary" size="sm">
              Code Quality
            </Button>
          </Link>
          {runQuery.data ? (
            <Link href={`/repositories/${runQuery.data.repository_id}`}>
              <Button variant="outline" size="sm">
                <ArrowLeft className="h-4 w-4" />
                Explorer
              </Button>
            </Link>
          ) : null}
        </div>
      }
    >
      {depsQuery.isLoading || !data ? (
        <p className="text-sm text-slate-400">Loading dependency graph...</p>
      ) : (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-4">
            <Card>
              <CardHeader>
                <CardDescription>Declared Packages</CardDescription>
                <CardTitle className="text-2xl">{data.declared_dependencies.length}</CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader>
                <CardDescription>Internal AST Edges</CardDescription>
                <CardTitle className="text-2xl">{data.edges.length}</CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader>
                <CardDescription>Circular Cycles</CardDescription>
                <CardTitle className="text-2xl">{data.circular_dependencies.length}</CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader>
                <CardDescription>Max Dependency Depth</CardDescription>
                <CardTitle className="text-2xl">{data.max_dependency_depth}</CardTitle>
              </CardHeader>
            </Card>
          </div>

          {data.circular_dependencies.length > 0 ? (
            <Card className="border-amber-500/40">
              <CardHeader>
                <CardTitle className="text-amber-300">
                  Circular Dependencies Detected ({data.circular_dependencies.length})
                </CardTitle>
                <CardDescription>
                  Detected via NetworkX simple cycle analysis on internal module imports.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-2 text-xs font-mono text-amber-200">
                {data.circular_dependencies.map((cycle, idx) => (
                  <div
                    key={idx}
                    className="rounded border border-amber-500/20 bg-amber-950/30 px-3 py-2"
                  >
                    {cycle.join("  →  ")} → {cycle[0]}
                  </div>
                ))}
              </CardContent>
            </Card>
          ) : (
            <StatusNotice
              tone="success"
              title="No circular internal dependencies detected"
              message="NetworkX cycle analysis found zero internal module import cycles in parsed JS/TS/Python files."
            />
          )}

          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Network className="h-4 w-4 text-blue-400" />
                  Module Coupling Hotspots
                </CardTitle>
                <CardDescription>
                  Fan-in (afferent), fan-out (efferent), and instability heuristic per module.
                </CardDescription>
              </CardHeader>
              <CardContent>
                {data.coupling_hotspots.length === 0 ? (
                  <p className="text-xs text-slate-500">No module nodes extracted.</p>
                ) : (
                  <div className="divide-y divide-slate-800 rounded-md border border-slate-800">
                    {data.coupling_hotspots.map((item) => (
                      <div
                        key={item.file_path}
                        className="flex items-center justify-between gap-2 px-3 py-2 text-xs"
                      >
                        <span className="truncate font-mono text-slate-200">{item.file_path}</span>
                        <div className="flex shrink-0 items-center gap-2">
                          <Badge tone="neutral">In: {item.fan_in}</Badge>
                          <Badge tone="neutral">Out: {item.fan_out}</Badge>
                          <Badge tone={item.instability >= 0.8 ? "amber" : "blue"}>
                            I={item.instability}
                          </Badge>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Package className="h-4 w-4 text-violet-400" />
                  Declared Package Dependencies
                </CardTitle>
                <CardDescription>
                  Parsed from repository manifests. Unused candidates are static heuristics.
                </CardDescription>
              </CardHeader>
              <CardContent>
                {data.declared_dependencies.length === 0 ? (
                  <p className="text-xs text-slate-500">No package manifest entries found.</p>
                ) : (
                  <div className="max-h-[420px] divide-y divide-slate-800 overflow-y-auto rounded-md border border-slate-800">
                    {data.declared_dependencies.map((dep) => (
                      <div
                        key={dep.id}
                        className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 text-xs"
                      >
                        <div>
                          <span className="font-mono font-medium text-slate-100">{dep.name}</span>
                          <span className="ml-2 text-slate-400">{dep.version_spec}</span>
                          <p className="text-[11px] text-slate-500">{dep.manifest_path}</p>
                        </div>
                        <div className="flex items-center gap-1.5">
                          <Badge tone="neutral">{dep.ecosystem}</Badge>
                          <Badge tone="blue">{dep.dependency_type}</Badge>
                          {dep.is_unused_candidate ? (
                            <Badge tone="amber">Unused Candidate (Heuristic)</Badge>
                          ) : null}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <GitCommit className="h-4 w-4 text-emerald-400" />
                Internal Dependency Edges &amp; Source Evidence ({data.edges.length})
              </CardTitle>
              <CardDescription>
                Every edge is backed by an extracted AST/Tree-sitter import statement.
              </CardDescription>
            </CardHeader>
            <CardContent>
              {data.edges.length === 0 ? (
                <p className="text-xs text-slate-500">No internal import edges resolved.</p>
              ) : (
                <div className="max-h-[420px] divide-y divide-slate-800 overflow-y-auto rounded-md border border-slate-800">
                  {data.edges.map((edge) => {
                    const src = nodeById.get(edge.source_node_id)?.qualified_name ?? edge.evidence_file;
                    const tgt = nodeById.get(edge.target_node_id)?.qualified_name ?? "unknown";
                    return (
                      <div
                        key={edge.id}
                        className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 text-xs"
                      >
                        <span className="font-mono text-slate-200">
                          {src} <span className="text-blue-400">→</span> {tgt}
                        </span>
                        <span className="font-mono text-[11px] text-slate-400">
                          {edge.evidence_file}:{edge.evidence_line}
                        </span>
                      </div>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </AppShell>
  );
}
