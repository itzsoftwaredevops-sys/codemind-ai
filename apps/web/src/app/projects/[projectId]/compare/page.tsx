"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, GitCompare } from "lucide-react";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { apiClient } from "@/lib/api";

function DeltaBadge({ value, invert = false }: { value: number; invert?: boolean }): React.ReactElement {
  const positiveGood = !invert;
  const tone =
    value === 0
      ? "neutral"
      : (value > 0 && positiveGood) || (value < 0 && !positiveGood)
        ? "green"
        : "red";
  const prefix = value > 0 ? "+" : "";
  return (
    <Badge tone={tone}>
      {prefix}
      {value}
    </Badge>
  );
}

export default function CompareRunsPage(): React.ReactElement {
  const params = useParams<{ projectId: string }>();
  const projectId = params.projectId;

  const runsQuery = useQuery({
    queryKey: ["project-runs", projectId],
    queryFn: () => apiClient.listProjectAnalysisRuns(projectId),
  });

  const completedRuns = React.useMemo(
    () => (runsQuery.data ?? []).filter((r) => r.status === "COMPLETED"),
    [runsQuery.data]
  );

  const [baseRunId, setBaseRunId] = React.useState("");
  const [targetRunId, setTargetRunId] = React.useState("");

  React.useEffect(() => {
    if (completedRuns.length >= 2 && (!baseRunId || !targetRunId)) {
      setTargetRunId(completedRuns[0]!.id);
      setBaseRunId(completedRuns[1]!.id);
    }
  }, [completedRuns, baseRunId, targetRunId]);

  const compareQuery = useQuery({
    queryKey: ["compare-runs", projectId, baseRunId, targetRunId],
    queryFn: () => apiClient.compareProjectSnapshots(projectId, baseRunId, targetRunId),
    enabled: Boolean(baseRunId && targetRunId),
  });

  const diff = compareQuery.data;

  return (
    <AppShell
      title="Snapshot & Commit Comparison"
      subtitle="Compare files, code quality deltas, and resolved vs introduced security findings across analysis runs"
      actions={
        <Link href={`/projects/${projectId}`}>
          <Button variant="outline" size="sm">
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Project
          </Button>
        </Link>
      }
    >
      <div className="space-y-6">
        {completedRuns.length < 2 ? (
          <EmptyState
            icon={<GitCompare className="h-5 w-5" />}
            title="At least two completed analysis runs are required"
            description="Upload or re-analyze a repository snapshot inside this project to compare structural, security, and quality deltas across commits."
          />
        ) : (
          <>
            <Card>
              <CardHeader>
                <CardTitle>Select Snapshots to Compare</CardTitle>
                <CardDescription>Choose baseline run and target comparison run.</CardDescription>
              </CardHeader>
              <CardContent className="grid gap-4 md:grid-cols-2">
                <div className="space-y-1">
                  <label className="text-xs text-slate-400">Baseline Run (Before)</label>
                  <select
                    value={baseRunId}
                    onChange={(e) => setBaseRunId(e.target.value)}
                    className="w-full rounded-md border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-slate-100"
                  >
                    {completedRuns.map((r) => (
                      <option key={r.id} value={r.id}>
                        {new Date(r.created_at).toLocaleString()} ({r.id.slice(0, 8)})
                      </option>
                    ))}
                  </select>
                </div>
                <div className="space-y-1">
                  <label className="text-xs text-slate-400">Target Run (After)</label>
                  <select
                    value={targetRunId}
                    onChange={(e) => setTargetRunId(e.target.value)}
                    className="w-full rounded-md border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-slate-100"
                  >
                    {completedRuns.map((r) => (
                      <option key={r.id} value={r.id}>
                        {new Date(r.created_at).toLocaleString()} ({r.id.slice(0, 8)})
                      </option>
                    ))}
                  </select>
                </div>
              </CardContent>
            </Card>

            {diff ? (
              <div className="space-y-4">
                <Card>
                  <CardContent className="flex flex-wrap items-center justify-between gap-4 py-4">
                    <div className="flex flex-wrap items-center gap-3 text-xs">
                      <span>Added files: {diff.files_delta.added_count}</span>
                      <span>Modified files: {diff.files_delta.modified_count}</span>
                      <span>Removed files: {diff.files_delta.removed_count}</span>
                    </div>
                    <Badge
                      tone={
                        diff.verdict === "IMPROVED"
                          ? "green"
                          : diff.verdict === "REGRESSED"
                            ? "red"
                            : "blue"
                      }
                    >
                      VERDICT: {diff.verdict}
                    </Badge>
                  </CardContent>
                </Card>

                <div className="grid gap-4 md:grid-cols-2">
                  <Card>
                    <CardHeader>
                      <CardTitle className="text-sm">Quality & Structural Deltas</CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-2 text-xs">
                      <div className="flex items-center justify-between">
                        <span>LOC Delta</span>
                        <DeltaBadge value={diff.metrics_delta.loc_delta} />
                      </div>
                      <div className="flex items-center justify-between">
                        <span>Avg Complexity Delta</span>
                        <DeltaBadge value={diff.metrics_delta.avg_complexity_delta} invert />
                      </div>
                      <div className="flex items-center justify-between">
                        <span>Maintainability Delta</span>
                        <DeltaBadge value={diff.metrics_delta.maintainability_delta} />
                      </div>
                      <div className="flex items-center justify-between">
                        <span>Duplication % Delta</span>
                        <DeltaBadge value={diff.metrics_delta.duplication_pct_delta} invert />
                      </div>
                      <div className="flex items-center justify-between">
                        <span>Circular Dependencies Delta</span>
                        <DeltaBadge value={diff.metrics_delta.circular_dependencies_delta} invert />
                      </div>
                      <div className="flex items-center justify-between">
                        <span>API Endpoints Delta</span>
                        <DeltaBadge value={diff.metrics_delta.api_endpoints_delta} />
                      </div>
                    </CardContent>
                  </Card>

                  <Card>
                    <CardHeader>
                      <CardTitle className="text-sm">Security Fingerprint Diff</CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-3 text-xs">
                      <div className="flex flex-wrap gap-2">
                        <Badge tone="green">
                          Resolved: {diff.security_delta.resolved_findings_count}
                        </Badge>
                        <Badge tone={diff.security_delta.new_findings_count > 0 ? "red" : "neutral"}>
                          New: {diff.security_delta.new_findings_count}
                        </Badge>
                        <Badge tone="neutral">
                          Unchanged: {diff.security_delta.unchanged_findings_count}
                        </Badge>
                      </div>
                      {diff.files_delta.added.length > 0 ? (
                        <div>
                          <p className="font-semibold text-emerald-300">Added Files</p>
                          <p className="font-mono text-slate-300">
                            {diff.files_delta.added.join(", ")}
                          </p>
                        </div>
                      ) : null}
                      {diff.files_delta.modified.length > 0 ? (
                        <div>
                          <p className="font-semibold text-amber-300">Modified Files</p>
                          <p className="font-mono text-slate-300">
                            {diff.files_delta.modified.join(", ")}
                          </p>
                        </div>
                      ) : null}
                      {diff.files_delta.removed.length > 0 ? (
                        <div>
                          <p className="font-semibold text-red-300">Removed Files</p>
                          <p className="font-mono text-slate-300">
                            {diff.files_delta.removed.join(", ")}
                          </p>
                        </div>
                      ) : null}
                    </CardContent>
                  </Card>
                </div>
              </div>
            ) : null}
          </>
        )}
      </div>
    </AppShell>
  );
}
