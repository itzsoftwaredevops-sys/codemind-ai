"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Activity, ArrowLeft, Copy } from "lucide-react";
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

export default function RunQualityPage(): React.ReactElement {
  const params = useParams<{ runId: string }>();
  const runId = params.runId;

  const runQuery = useQuery({
    queryKey: ["analysis-run", runId],
    queryFn: () => apiClient.getAnalysisRun(runId),
    retry: false,
  });

  const qualityQuery = useQuery({
    queryKey: ["run-quality", runId],
    queryFn: () => apiClient.getRunQuality(runId),
    retry: false,
  });

  if (qualityQuery.error) {
    const err = qualityQuery.error;
    return (
      <AppShell title="Code Quality Intelligence">
        <div className="space-y-4">
          <StatusNotice
            tone="error"
            title={err instanceof ApiClientError && err.status === 403 ? "Access Denied" : "Error"}
            message={err instanceof Error ? err.message : "Unable to load quality metrics."}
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

  const data = qualityQuery.data;
  const summary = data?.summary ?? {};

  return (
    <AppShell
      title="Code Quality Intelligence"
      subtitle={`Analysis Run ${runId.slice(0, 8)} — Measured AST metrics vs. heuristic indicators`}
      actions={
        <div className="flex items-center gap-2">
          <Link href={`/analysis/${runId}/dependencies`}>
            <Button variant="secondary" size="sm">
              Dependencies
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
      {qualityQuery.isLoading || !data ? (
        <p className="text-sm text-slate-400">Loading code quality metrics...</p>
      ) : (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardDescription>Source SLOC</CardDescription>
                  <Badge tone="blue">MEASURED</Badge>
                </div>
                <CardTitle className="text-2xl">{String(summary.total_sloc ?? 0)}</CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardDescription>Functions</CardDescription>
                  <Badge tone="blue">MEASURED</Badge>
                </div>
                <CardTitle className="text-2xl">{String(summary.total_functions ?? 0)}</CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardDescription>Max Complexity</CardDescription>
                  <Badge tone="blue">MEASURED</Badge>
                </div>
                <CardTitle className="text-2xl">{String(summary.max_complexity ?? 0)}</CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardDescription>Duplication</CardDescription>
                  <Badge tone="blue">MEASURED</Badge>
                </div>
                <CardTitle className="text-2xl">{String(summary.duplication_pct ?? 0)}%</CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardDescription>Maintainability</CardDescription>
                  <Badge tone="violet">HEURISTIC</Badge>
                </div>
                <CardTitle className="text-2xl">
                  {data.repo_metric ? `${data.repo_metric.maintainability_score}/100` : "N/A"}
                </CardTitle>
              </CardHeader>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Activity className="h-4 w-4 text-blue-400" />
                Function &amp; Method Complexity Hotspots ({data.function_hotspots.length})
              </CardTitle>
              <CardDescription>
                Ranked by measured cyclomatic complexity and lines of code.
              </CardDescription>
            </CardHeader>
            <CardContent>
              {data.function_hotspots.length === 0 ? (
                <p className="text-xs text-slate-500">No functions extracted.</p>
              ) : (
                <div className="max-h-[420px] divide-y divide-slate-800 overflow-y-auto rounded-md border border-slate-800">
                  {data.function_hotspots.map((fn) => {
                    const smells = Array.isArray(fn.details?.smells)
                      ? (fn.details.smells as string[])
                      : [];
                    return (
                      <div
                        key={fn.id}
                        className="flex flex-wrap items-center justify-between gap-2 px-3 py-2.5 text-xs"
                      >
                        <div>
                          <span className="font-mono font-medium text-slate-100">
                            {fn.symbol_name ?? "<anonymous>"}
                          </span>
                          <span className="ml-2 text-slate-400">
                            lines {String(fn.details?.start_line ?? "?")}–
                            {String(fn.details?.end_line ?? "?")} ({fn.loc} LOC)
                          </span>
                        </div>
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Badge
                            tone={
                              fn.cyclomatic_complexity >= 10
                                ? "red"
                                : fn.cyclomatic_complexity >= 6
                                ? "amber"
                                : "green"
                            }
                          >
                            CC: {fn.cyclomatic_complexity}
                          </Badge>
                          <Badge tone="neutral">Nesting: {fn.max_nesting}</Badge>
                          {smells.map((s) => (
                            <Badge key={s} tone="amber">
                              {s}
                            </Badge>
                          ))}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Copy className="h-4 w-4 text-amber-400" />
                Detected Code Duplication Blocks ({data.duplication_blocks.length})
              </CardTitle>
              <CardDescription>
                Exact 6+ line normalized non-comment blocks repeated across source files.
              </CardDescription>
            </CardHeader>
            <CardContent>
              {data.duplication_blocks.length === 0 ? (
                <p className="text-xs text-slate-500">No duplicated blocks detected.</p>
              ) : (
                <div className="divide-y divide-slate-800 rounded-md border border-slate-800">
                  {data.duplication_blocks.map((blk, idx) => (
                    <div
                      key={idx}
                      className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 font-mono text-xs"
                    >
                      <span className="text-slate-200">
                        {String(blk.file_a)}:{String(blk.line_a)} ↔ {String(blk.file_b)}:
                        {String(blk.line_b)}
                      </span>
                      <Badge tone="amber">{String(blk.line_count)} lines</Badge>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </AppShell>
  );
}
