"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, ArrowLeftRight, GitCompare } from "lucide-react";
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
  Select,
  StatusNotice,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { apiClient } from "@/lib/api";

function DeltaBadge({
  value,
  invert = false,
}: {
  value: number;
  invert?: boolean | undefined;
}): React.ReactElement {
  const positiveGood = !invert;
  const tone =
    value === 0
      ? "neutral"
      : (value > 0 && positiveGood) || (value < 0 && !positiveGood)
        ? "success"
        : "error";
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
  const uncomparable = diff?.security_delta.uncomparable_scanners ?? [];
  const unassessedCount = diff?.security_delta.unassessed_findings_count ?? 0;

  return (
    <AppShell
      title="Snapshot & Commit Comparison"
      subtitle="Compare files, code quality deltas, and security fingerprints without falsely resolving missing scanners"
      breadcrumbs={[
        { label: "Projects", href: "/projects" },
        { label: "Project", href: `/projects/${projectId}` },
        { label: "Compare" },
      ]}
      actions={
        <Link href={`/projects/${projectId}`} className={buttonClasses({ variant: "outline", size: "sm" })}>
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          Back to Project
        </Link>
      }
    >
      <div className="space-y-5">
        {completedRuns.length < 2 ? (
          <EmptyState
            icon={<GitCompare className="h-5 w-5" />}
            title="At least two completed analysis runs are required"
            description="Upload or re-analyze a repository snapshot inside this project to compare structural, security, and quality deltas across runs."
          />
        ) : (
          <>
            <Card>
              <CardHeader>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <CardTitle className="text-base">Select Snapshots to Compare</CardTitle>
                    <CardDescription className="text-xs">
                      Choose baseline (before) and target (after) runs.
                    </CardDescription>
                  </div>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      const prevBase = baseRunId;
                      setBaseRunId(targetRunId);
                      setTargetRunId(prevBase);
                    }}
                  >
                    <ArrowLeftRight className="h-3.5 w-3.5" aria-hidden="true" />
                    Swap direction
                  </Button>
                </div>
              </CardHeader>
              <CardContent className="grid gap-4 md:grid-cols-2">
                <div className="space-y-1">
                  <label htmlFor="base-run" className="text-xs text-[#B0B3BC]">
                    Baseline Run (Before)
                  </label>
                  <Select
                    id="base-run"
                    value={baseRunId}
                    onChange={(e) => setBaseRunId(e.target.value)}
                    className="w-full text-xs"
                  >
                    {completedRuns.map((r) => (
                      <option key={r.id} value={r.id}>
                        {new Date(r.created_at).toLocaleString()} ({r.id.slice(0, 8)})
                      </option>
                    ))}
                  </Select>
                </div>
                <div className="space-y-1">
                  <label htmlFor="target-run" className="text-xs text-[#B0B3BC]">
                    Target Run (After)
                  </label>
                  <Select
                    id="target-run"
                    value={targetRunId}
                    onChange={(e) => setTargetRunId(e.target.value)}
                    className="w-full text-xs"
                  >
                    {completedRuns.map((r) => (
                      <option key={r.id} value={r.id}>
                        {new Date(r.created_at).toLocaleString()} ({r.id.slice(0, 8)})
                      </option>
                    ))}
                  </Select>
                </div>
              </CardContent>
            </Card>

            {diff ? (
              <div className="space-y-4">
                {uncomparable.length > 0 ? (
                  <StatusNotice
                    tone="warning"
                    title="Scanner coverage changed between runs"
                    message={`Scanner(s) ${uncomparable.join(", ")} ran in the baseline snapshot but did not execute in the target snapshot. ${unassessedCount} finding(s) are marked UNASSESSED — never resolved.`}
                  />
                ) : null}

                <Card>
                  <CardContent className="flex flex-wrap items-center justify-between gap-4 py-4">
                    <div className="flex flex-wrap items-center gap-4 text-xs tabular-nums">
                      <span>Added files: <strong className="text-[#F5F4EF]">{diff.files_delta.added_count}</strong></span>
                      <span>Modified files: <strong className="text-[#F5F4EF]">{diff.files_delta.modified_count}</strong></span>
                      <span>Removed files: <strong className="text-[#F5F4EF]">{diff.files_delta.removed_count}</strong></span>
                    </div>
                    <Badge
                      tone={
                        diff.verdict === "IMPROVED"
                          ? "success"
                          : diff.verdict === "REGRESSED"
                            ? "error"
                            : diff.verdict === "INCOMPARABLE"
                              ? "warning"
                              : "gold"
                      }
                    >
                      VERDICT: {diff.verdict}
                    </Badge>
                  </CardContent>
                </Card>

                <div className="grid gap-4 md:grid-cols-2">
                  <Card>
                    <CardHeader>
                      <CardTitle className="text-sm">Quality &amp; Structural Deltas</CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-2.5 text-xs tabular-nums">
                      <div className="flex items-center justify-between">
                        <span className="text-[#B0B3BC]">LOC Delta</span>
                        <DeltaBadge value={diff.metrics_delta.loc_delta} />
                      </div>
                      <div className="flex items-center justify-between">
                        <span className="text-[#B0B3BC]">Avg Complexity Delta</span>
                        <DeltaBadge value={diff.metrics_delta.avg_complexity_delta} invert />
                      </div>
                      <div className="flex items-center justify-between">
                        <span className="text-[#B0B3BC]">Maintainability Delta</span>
                        <DeltaBadge value={diff.metrics_delta.maintainability_delta} />
                      </div>
                      <div className="flex items-center justify-between">
                        <span className="text-[#B0B3BC]">Duplication % Delta</span>
                        <DeltaBadge value={diff.metrics_delta.duplication_pct_delta} invert />
                      </div>
                      <div className="flex items-center justify-between">
                        <span className="text-[#B0B3BC]">Circular Dependencies Delta</span>
                        <DeltaBadge value={diff.metrics_delta.circular_dependencies_delta} invert />
                      </div>
                      <div className="flex items-center justify-between">
                        <span className="text-[#B0B3BC]">API Endpoints Delta</span>
                        <DeltaBadge value={diff.metrics_delta.api_endpoints_delta} />
                      </div>
                    </CardContent>
                  </Card>

                  <Card>
                    <CardHeader>
                      <CardTitle className="text-sm">Security Fingerprint Diff</CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-3 text-xs tabular-nums">
                      <div className="flex flex-wrap gap-2">
                        <Badge tone="success">
                          Resolved: {diff.security_delta.resolved_findings_count}
                        </Badge>
                        <Badge tone={diff.security_delta.new_findings_count > 0 ? "error" : "neutral"}>
                          New: {diff.security_delta.new_findings_count}
                        </Badge>
                        <Badge tone="neutral">
                          Unchanged: {diff.security_delta.unchanged_findings_count}
                        </Badge>
                        <Badge tone={unassessedCount > 0 ? "warning" : "neutral"}>
                          Unassessed: {unassessedCount}
                        </Badge>
                      </div>
                      {diff.files_delta.added.length > 0 ? (
                        <div>
                          <p className="font-semibold text-[#89D8B4]">Added Files</p>
                          <p className="font-mono text-[#F5F4EF]">
                            {diff.files_delta.added.join(", ")}
                          </p>
                        </div>
                      ) : null}
                      {diff.files_delta.modified.length > 0 ? (
                        <div>
                          <p className="font-semibold text-[#FFAE6B]">Modified Files</p>
                          <p className="font-mono text-[#F5F4EF]">
                            {diff.files_delta.modified.join(", ")}
                          </p>
                        </div>
                      ) : null}
                      {diff.files_delta.removed.length > 0 ? (
                        <div>
                          <p className="font-semibold text-[#FF8989]">Removed Files</p>
                          <p className="font-mono text-[#F5F4EF]">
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
