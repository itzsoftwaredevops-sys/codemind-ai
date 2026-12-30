"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Activity, ArrowLeft, Copy } from "lucide-react";
import {
  Badge,
  buttonClasses,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Select,
  Skeleton,
  StatusNotice,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRow,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { CodeEvidenceLink } from "@/components/code-evidence-link";
import { ApiClientError, apiClient } from "@/lib/api";

export default function RunQualityPage(): React.ReactElement {
  const params = useParams<{ runId: string }>();
  const runId = params.runId;
  const [sortBy, setSortBy] = React.useState<"complexity" | "loc" | "nesting">("complexity");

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
      <AppShell title="Code Quality">
        <div className="space-y-4">
          <StatusNotice
            tone="error"
            title={err instanceof ApiClientError && err.status === 403 ? "Access Denied" : "Error"}
            message={err instanceof Error ? err.message : "Unable to load quality metrics."}
          />
          <Link href="/quality" className={buttonClasses({ variant: "outline", size: "sm" })}>
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to Code Quality
          </Link>
        </div>
      </AppShell>
    );
  }

  const data = qualityQuery.data;
  const summary = data?.summary ?? {};
  const repoId = runQuery.data?.repository_id;
  const currentPath = `/analysis/${runId}/quality`;

  const sortedHotspots = [...(data?.function_hotspots ?? [])].sort((a, b) => {
    if (sortBy === "loc") return b.loc - a.loc;
    if (sortBy === "nesting") return b.max_nesting - a.max_nesting;
    return b.cyclomatic_complexity - a.cyclomatic_complexity;
  });

  return (
    <AppShell
      title="Code Quality"
      subtitle={`Run ${runId.slice(0, 8)} · Measured AST metrics distinguished from heuristic maintainability`}
      breadcrumbs={[
        { label: "Code Quality", href: "/quality" },
        { label: `Run ${runId.slice(0, 8)}` },
      ]}
      actions={
        <div className="flex flex-wrap items-center gap-2">
          <Link href={`/analysis/${runId}/dependencies`} className={buttonClasses({ variant: "secondary", size: "sm" })}>
            Dependencies
          </Link>
          {repoId ? (
            <Link href={`/repositories/${repoId}?run_id=${runId}`} className={buttonClasses({ variant: "outline", size: "sm" })}>
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Explorer
            </Link>
          ) : null}
        </div>
      }
    >
      {qualityQuery.isLoading || !data ? (
        <Skeleton className="h-96 w-full" />
      ) : (
        <div className="space-y-5">
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5 tabular-nums">
            <Card>
              <CardHeader className="p-4">
                <div className="flex items-center justify-between gap-1">
                  <CardDescription className="text-xs">Source SLOC</CardDescription>
                  <Badge tone="success">MEASURED</Badge>
                </div>
                <CardTitle className="text-2xl">{String(summary.total_sloc ?? 0)}</CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader className="p-4">
                <div className="flex items-center justify-between gap-1">
                  <CardDescription className="text-xs">Functions</CardDescription>
                  <Badge tone="success">MEASURED</Badge>
                </div>
                <CardTitle className="text-2xl">{String(summary.total_functions ?? 0)}</CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader className="p-4">
                <div className="flex items-center justify-between gap-1">
                  <CardDescription className="text-xs">Max CC</CardDescription>
                  <Badge tone="success">MEASURED</Badge>
                </div>
                <CardTitle className="text-2xl">{String(summary.max_complexity ?? 0)}</CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader className="p-4">
                <div className="flex items-center justify-between gap-1">
                  <CardDescription className="text-xs">Duplication</CardDescription>
                  <Badge tone="success">MEASURED</Badge>
                </div>
                <CardTitle className="text-2xl">{String(summary.duplication_pct ?? 0)}%</CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader className="p-4">
                <div className="flex items-center justify-between gap-1">
                  <CardDescription className="text-xs">Maintainability</CardDescription>
                  <Badge tone="gold">HEURISTIC</Badge>
                </div>
                <CardTitle className="text-2xl">
                  {data.repo_metric ? `${data.repo_metric.maintainability_score}/100` : "N/A"}
                </CardTitle>
              </CardHeader>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <Activity className="h-4 w-4 text-[#EFC575]" aria-hidden="true" />
                    Function &amp; Method Hotspots ({sortedHotspots.length})
                  </CardTitle>
                  <CardDescription className="text-xs">
                    Measured cyclomatic complexity, nesting depth, and LOC per symbol.
                  </CardDescription>
                </div>
                <Select
                  aria-label="Sort hotspots by"
                  value={sortBy}
                  onChange={(e) => setSortBy(e.target.value as "complexity" | "loc" | "nesting")}
                  className="text-xs"
                >
                  <option value="complexity">Sort: Complexity</option>
                  <option value="loc">Sort: LOC</option>
                  <option value="nesting">Sort: Nesting depth</option>
                </Select>
              </div>
            </CardHeader>
            <CardContent>
              {sortedHotspots.length === 0 ? (
                <p className="text-xs text-[#B0B3BC]">No functions extracted.</p>
              ) : (
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableHeaderCell>Symbol</TableHeaderCell>
                      <TableHeaderCell>Lines</TableHeaderCell>
                      <TableHeaderCell>Complexity</TableHeaderCell>
                      <TableHeaderCell>Nesting</TableHeaderCell>
                      <TableHeaderCell>LOC</TableHeaderCell>
                      <TableHeaderCell>Smells</TableHeaderCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {sortedHotspots.map((fn) => {
                      const smells = Array.isArray(fn.details?.smells)
                        ? (fn.details.smells as string[])
                        : [];
                      return (
                        <TableRow key={fn.id}>
                          <TableCell className="font-mono font-medium">
                            {fn.symbol_name ?? "<anonymous>"}
                          </TableCell>
                          <TableCell className="font-mono text-[#B0B3BC] tabular-nums">
                            {String(fn.details?.start_line ?? "?")}–
                            {String(fn.details?.end_line ?? "?")}
                          </TableCell>
                          <TableCell>
                            <Badge
                              tone={
                                fn.cyclomatic_complexity >= 10
                                  ? "error"
                                  : fn.cyclomatic_complexity >= 6
                                    ? "warning"
                                    : "success"
                              }
                            >
                              CC {fn.cyclomatic_complexity}
                            </Badge>
                          </TableCell>
                          <TableCell className="tabular-nums">{fn.max_nesting}</TableCell>
                          <TableCell className="tabular-nums">{fn.loc}</TableCell>
                          <TableCell>
                            <div className="flex flex-wrap gap-1">
                              {smells.length === 0 ? (
                                <span className="text-[#686B73]">—</span>
                              ) : (
                                smells.map((s) => (
                                  <Badge key={s} tone="warning">
                                    {s}
                                  </Badge>
                                ))
                              )}
                            </div>
                          </TableCell>
                        </TableRow>
                      );
                    })}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <Copy className="h-4 w-4 text-[#FFAE6B]" aria-hidden="true" />
                Duplication Blocks ({data.duplication_blocks.length})
              </CardTitle>
              <CardDescription className="text-xs">
                Exact 6+ line normalized non-comment blocks repeated across source files.
              </CardDescription>
            </CardHeader>
            <CardContent>
              {data.duplication_blocks.length === 0 ? (
                <p className="text-xs text-[#B0B3BC]">No duplicated blocks detected.</p>
              ) : (
                <div className="divide-y divide-[#2C2D30] rounded-[8px] border border-[#2C2D30]">
                  {data.duplication_blocks.map((blk, idx) => (
                    <div
                      key={idx}
                      className="flex flex-wrap items-center justify-between gap-2 px-3 py-2.5 text-xs"
                    >
                      <div className="flex flex-wrap items-center gap-2">
                        <CodeEvidenceLink
                          repositoryId={repoId}
                          runId={runId}
                          filePath={String(blk.file_a)}
                          startLine={Number(blk.line_a)}
                          fromPath={currentPath}
                        />
                        <span className="text-[#686B73]">↔</span>
                        <CodeEvidenceLink
                          repositoryId={repoId}
                          runId={runId}
                          filePath={String(blk.file_b)}
                          startLine={Number(blk.line_b)}
                          fromPath={currentPath}
                        />
                      </div>
                      <Badge tone="warning">{String(blk.line_count)} lines</Badge>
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
