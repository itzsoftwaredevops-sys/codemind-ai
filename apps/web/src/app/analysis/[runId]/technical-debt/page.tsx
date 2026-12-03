"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, ListChecks } from "lucide-react";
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

export default function RunTechnicalDebtPage(): React.ReactElement {
  const params = useParams<{ runId: string }>();
  const runId = params.runId;
  const [categoryFilter, setCategoryFilter] = React.useState("");

  const runQuery = useQuery({
    queryKey: ["analysis-run", runId],
    queryFn: () => apiClient.getAnalysisRun(runId),
    retry: false,
  });

  const debtQuery = useQuery({
    queryKey: ["run-debt", runId, categoryFilter],
    queryFn: () => apiClient.getRunTechnicalDebt(runId, categoryFilter || undefined),
    retry: false,
  });

  if (debtQuery.error) {
    const err = debtQuery.error;
    return (
      <AppShell title="Technical Debt Register">
        <div className="space-y-4">
          <StatusNotice
            tone="error"
            title={err instanceof ApiClientError && err.status === 403 ? "Access Denied" : "Error"}
            message={err instanceof Error ? err.message : "Unable to load technical debt."}
          />
          <Link href="/technical-debt">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-4 w-4" />
              Back to Technical Debt
            </Button>
          </Link>
        </div>
      </AppShell>
    );
  }

  const data = debtQuery.data;

  return (
    <AppShell
      title="Technical Debt Register"
      subtitle={`Analysis Run ${runId.slice(0, 8)} — Prioritized hotspots and estimated effort ranges`}
      actions={
        <div className="flex items-center gap-2">
          <Link href={`/analysis/${runId}/security`}>
            <Button variant="secondary" size="sm">
              Security Findings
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
      {debtQuery.isLoading || !data ? (
        <p className="text-sm text-slate-400">Loading technical debt register...</p>
      ) : (
        <div className="space-y-6">
          <StatusNotice
            tone="info"
            title="Estimated Effort Ranges"
            message="Remediation effort hours below are heuristic planning estimates derived from structural complexity, coupling, duplication, and finding severity—never measured facts."
          />

          <div className="grid gap-4 sm:grid-cols-2">
            <Card>
              <CardHeader>
                <CardDescription>Total Debt Items</CardDescription>
                <CardTitle className="text-2xl">{data.items.length}</CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardDescription>Estimated Effort Range</CardDescription>
                  <Badge tone="violet">ESTIMATE</Badge>
                </div>
                <CardTitle className="text-2xl">
                  {data.total_estimated_min_hrs}–{data.total_estimated_max_hrs} hrs
                </CardTitle>
              </CardHeader>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <ListChecks className="h-4 w-4 text-blue-400" />
                    Prioritized Register ({data.items.length})
                  </CardTitle>
                  <CardDescription>Ordered by deterministic priority score (0–100).</CardDescription>
                </div>
                <select
                  value={categoryFilter}
                  onChange={(e) => setCategoryFilter(e.target.value)}
                  className="h-9 rounded-md border border-slate-700 bg-slate-950 px-2.5 text-xs text-slate-200"
                >
                  <option value="">All categories</option>
                  <option value="SECURITY">SECURITY</option>
                  <option value="VULNERABLE_DEPENDENCY">VULNERABLE_DEPENDENCY</option>
                  <option value="ARCHITECTURE_CYCLE">ARCHITECTURE_CYCLE</option>
                  <option value="COMPLEXITY">COMPLEXITY</option>
                  <option value="HIGH_COUPLING">HIGH_COUPLING</option>
                  <option value="DUPLICATION">DUPLICATION</option>
                  <option value="UNUSED_DEPENDENCY">UNUSED_DEPENDENCY</option>
                </select>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              {data.items.length === 0 ? (
                <p className="text-xs text-slate-400">No technical debt items recorded.</p>
              ) : (
                data.items.map((item) => (
                  <div
                    key={item.id}
                    className="space-y-2 rounded-md border border-slate-800 bg-slate-950/60 p-4 text-xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge
                          tone={
                            item.risk_level === "CRITICAL" || item.risk_level === "HIGH"
                              ? "red"
                              : item.risk_level === "MEDIUM"
                              ? "amber"
                              : "blue"
                          }
                        >
                          {item.risk_level} · P{item.priority_score}
                        </Badge>
                        <Badge tone="neutral">{item.category}</Badge>
                        <Badge tone="violet">
                          Est. {item.estimated_effort_min_hrs}–{item.estimated_effort_max_hrs} hrs
                        </Badge>
                      </div>
                    </div>
                    <h4 className="text-sm font-semibold text-slate-100">{item.title}</h4>
                    <p className="font-mono text-[11px] text-slate-400">{item.evidence_ref}</p>
                    <p className="text-slate-300">{item.remediation_summary}</p>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </AppShell>
  );
}
