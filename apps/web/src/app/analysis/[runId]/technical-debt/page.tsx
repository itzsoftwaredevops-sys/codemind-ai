"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, ListChecks } from "lucide-react";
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
      <AppShell title="Technical Debt">
        <div className="space-y-4">
          <StatusNotice
            tone="error"
            title={err instanceof ApiClientError && err.status === 403 ? "Access Denied" : "Error"}
            message={err instanceof Error ? err.message : "Unable to load technical debt."}
          />
          <Link href="/technical-debt" className={buttonClasses({ variant: "outline", size: "sm" })}>
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to Technical Debt
          </Link>
        </div>
      </AppShell>
    );
  }

  const data = debtQuery.data;
  const repoId = runQuery.data?.repository_id;

  return (
    <AppShell
      title="Technical Debt"
      subtitle={`Run ${runId.slice(0, 8)} · Prioritized hotspots and heuristic effort ranges`}
      breadcrumbs={[
        { label: "Technical Debt", href: "/technical-debt" },
        { label: `Run ${runId.slice(0, 8)}` },
      ]}
      actions={
        <div className="flex flex-wrap items-center gap-2">
          <Link href={`/analysis/${runId}/security`} className={buttonClasses({ variant: "secondary", size: "sm" })}>
            Security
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
      {debtQuery.isLoading || !data ? (
        <Skeleton className="h-96 w-full" />
      ) : (
        <div className="space-y-5">
          <StatusNotice
            tone="info"
            title="Estimated Effort Ranges"
            message="Remediation effort hours below are heuristic planning estimates derived from structural complexity, coupling, duplication, and finding severity — never recorded engineering hours."
          />

          <div className="grid gap-3 sm:grid-cols-2 tabular-nums">
            <Card>
              <CardHeader className="p-4">
                <CardDescription className="text-xs">Total Debt Items</CardDescription>
                <CardTitle className="text-2xl">{data.items.length}</CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader className="p-4">
                <div className="flex items-center justify-between">
                  <CardDescription className="text-xs">Estimated Effort Range</CardDescription>
                  <Badge tone="gold">ESTIMATE</Badge>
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
                  <CardTitle className="flex items-center gap-2 text-base">
                    <ListChecks className="h-4 w-4 text-[#EFC575]" aria-hidden="true" />
                    Prioritized Register ({data.items.length})
                  </CardTitle>
                  <CardDescription className="text-xs">
                    Ordered by deterministic priority score (0–100).
                  </CardDescription>
                </div>
                <Select
                  aria-label="Filter by debt category"
                  value={categoryFilter}
                  onChange={(e) => setCategoryFilter(e.target.value)}
                  className="text-xs"
                >
                  <option value="">All categories</option>
                  <option value="SECURITY">SECURITY</option>
                  <option value="VULNERABLE_DEPENDENCY">VULNERABLE_DEPENDENCY</option>
                  <option value="ARCHITECTURE_CYCLE">ARCHITECTURE_CYCLE</option>
                  <option value="COMPLEXITY">COMPLEXITY</option>
                  <option value="HIGH_COUPLING">HIGH_COUPLING</option>
                  <option value="DUPLICATION">DUPLICATION</option>
                  <option value="UNUSED_DEPENDENCY">UNUSED_DEPENDENCY</option>
                </Select>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              {data.items.length === 0 ? (
                <p className="text-xs text-[#B0B3BC]">No technical debt items recorded.</p>
              ) : (
                data.items.map((item) => (
                  <div
                    key={item.id}
                    className="space-y-2 rounded-[8px] border border-[#2C2D30] bg-[#0C0D0F] p-4 text-xs"
                  >
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge
                        tone={
                          item.risk_level === "CRITICAL" || item.risk_level === "HIGH"
                            ? "error"
                            : item.risk_level === "MEDIUM"
                              ? "warning"
                              : "info"
                        }
                      >
                        {item.risk_level} · P{item.priority_score}
                      </Badge>
                      <Badge tone="neutral">{item.category}</Badge>
                      <Badge tone="gold">
                        Est. {item.estimated_effort_min_hrs}–{item.estimated_effort_max_hrs} hrs
                      </Badge>
                    </div>
                    <h4 className="text-sm font-semibold text-[#F5F4EF]">{item.title}</h4>
                    <p className="font-mono text-[11px] text-[#EFC575]">{item.evidence_ref}</p>
                    <p className="text-[#B0B3BC]">{item.remediation_summary}</p>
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
