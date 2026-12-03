"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, ShieldAlert } from "lucide-react";
import type { VerificationStatus } from "@codemind/shared";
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

function severityTone(sev: string): "red" | "amber" | "blue" | "neutral" {
  if (sev === "CRITICAL" || sev === "HIGH") return "red";
  if (sev === "MEDIUM") return "amber";
  if (sev === "LOW") return "blue";
  return "neutral";
}

export default function RunSecurityPage(): React.ReactElement {
  const params = useParams<{ runId: string }>();
  const runId = params.runId;
  const queryClient = useQueryClient();

  const [severityFilter, setSeverityFilter] = React.useState("");
  const [statusFilter, setStatusFilter] = React.useState("");
  const [triageError, setTriageError] = React.useState<string | null>(null);

  const runQuery = useQuery({
    queryKey: ["analysis-run", runId],
    queryFn: () => apiClient.getAnalysisRun(runId),
    retry: false,
  });

  const secQuery = useQuery({
    queryKey: ["run-security", runId, severityFilter, statusFilter],
    queryFn: () =>
      apiClient.getRunSecurity(runId, {
        severity: severityFilter || undefined,
        verification_status: statusFilter || undefined,
      }),
    retry: false,
  });

  const triageMutation = useMutation({
    mutationFn: ({
      findingId,
      verification_status,
    }: {
      findingId: string;
      verification_status: VerificationStatus;
    }) => apiClient.updateSecurityFindingStatus(findingId, verification_status),
    onSuccess: () => {
      setTriageError(null);
      void queryClient.invalidateQueries({ queryKey: ["run-security", runId] });
    },
    onError: (err) => {
      setTriageError(
        err instanceof ApiClientError ? err.message : "Could not update finding status."
      );
    },
  });

  if (secQuery.error) {
    const err = secQuery.error;
    return (
      <AppShell title="Security Intelligence">
        <div className="space-y-4">
          <StatusNotice
            tone="error"
            title={err instanceof ApiClientError && err.status === 403 ? "Access Denied" : "Error"}
            message={err instanceof Error ? err.message : "Unable to load security scan."}
          />
          <Link href="/security">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-4 w-4" />
              Back to Security
            </Button>
          </Link>
        </div>
      </AppShell>
    );
  }

  const data = secQuery.data;

  return (
    <AppShell
      title="Security Intelligence"
      subtitle={`Analysis Run ${runId.slice(0, 8)} — Scanner coverage, redacted findings, and triage`}
      actions={
        <div className="flex items-center gap-2">
          <Link href={`/analysis/${runId}/technical-debt`}>
            <Button variant="secondary" size="sm">
              Technical Debt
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
      {secQuery.isLoading || !data ? (
        <p className="text-sm text-slate-400">Loading security findings...</p>
      ) : (
        <div className="space-y-6">
          {triageError ? <StatusNotice tone="error" message={triageError} /> : null}

          <Card>
            <CardHeader>
              <CardTitle>Scanner Execution Coverage</CardTitle>
              <CardDescription>
                Tool availability and execution status are reported transparently without
                fabricated findings.
              </CardDescription>
            </CardHeader>
            <CardContent className="grid gap-3 md:grid-cols-3">
              {data.scanners.map((sc) => (
                <div
                  key={sc.scanner}
                  className="rounded-md border border-slate-800 bg-slate-950/60 p-3 text-xs space-y-1.5"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-slate-100">{sc.scanner}</span>
                    <Badge tone={sc.status === "EXECUTED" ? "green" : "amber"}>
                      {sc.status}
                    </Badge>
                  </div>
                  <p className="text-slate-400">{sc.detail}</p>
                </div>
              ))}
            </CardContent>
          </Card>

          <div className="grid gap-3 sm:grid-cols-5">
            {["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFORMATIONAL"].map((sev) => (
              <Card key={sev}>
                <CardHeader>
                  <CardDescription>{sev}</CardDescription>
                  <CardTitle className="text-2xl">
                    {data.severity_counts[sev] ?? 0}
                  </CardTitle>
                </CardHeader>
              </Card>
            ))}
          </div>

          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <ShieldAlert className="h-4 w-4 text-rose-400" />
                    Findings ({data.findings.length})
                  </CardTitle>
                  <CardDescription>
                    Sensitive literals are redacted prior to storage and UI display.
                  </CardDescription>
                </div>
                <div className="flex flex-wrap gap-2">
                  <select
                    value={severityFilter}
                    onChange={(e) => setSeverityFilter(e.target.value)}
                    className="h-9 rounded-md border border-slate-700 bg-slate-950 px-2.5 text-xs text-slate-200"
                  >
                    <option value="">All severities</option>
                    <option value="CRITICAL">CRITICAL</option>
                    <option value="HIGH">HIGH</option>
                    <option value="MEDIUM">MEDIUM</option>
                    <option value="LOW">LOW</option>
                    <option value="INFORMATIONAL">INFORMATIONAL</option>
                  </select>
                  <select
                    value={statusFilter}
                    onChange={(e) => setStatusFilter(e.target.value)}
                    className="h-9 rounded-md border border-slate-700 bg-slate-950 px-2.5 text-xs text-slate-200"
                  >
                    <option value="">All statuses</option>
                    <option value="OPEN">OPEN</option>
                    <option value="FALSE_POSITIVE">FALSE_POSITIVE</option>
                    <option value="DISMISSED">DISMISSED</option>
                    <option value="RESOLVED">RESOLVED</option>
                  </select>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              {data.findings.length === 0 ? (
                <p className="text-xs text-slate-400">
                  No findings match the current filter across executed scanners.
                </p>
              ) : (
                data.findings.map((finding) => (
                  <div
                    key={finding.id}
                    className="space-y-3 rounded-md border border-slate-800 bg-slate-950/60 p-4 text-xs"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <Badge tone={severityTone(finding.severity)}>{finding.severity}</Badge>
                          <Badge tone="neutral">Confidence: {finding.confidence}</Badge>
                          <Badge tone="blue">{finding.detection_source}</Badge>
                          <Badge
                            tone={finding.verification_status === "OPEN" ? "amber" : "green"}
                          >
                            {finding.verification_status}
                          </Badge>
                        </div>
                        <h4 className="text-sm font-semibold text-slate-100">{finding.title}</h4>
                        <p className="font-mono text-[11px] text-slate-400">
                          {finding.file_path}:{finding.start_line} · {finding.rule_id}
                        </p>
                      </div>

                      <div className="flex flex-wrap gap-1.5">
                        {finding.verification_status !== "FALSE_POSITIVE" ? (
                          <Button
                            variant="outline"
                            size="sm"
                            disabled={triageMutation.isPending}
                            onClick={() =>
                              triageMutation.mutate({
                                findingId: finding.id,
                                verification_status: "FALSE_POSITIVE",
                              })
                            }
                          >
                            False Positive
                          </Button>
                        ) : null}
                        {finding.verification_status !== "DISMISSED" ? (
                          <Button
                            variant="outline"
                            size="sm"
                            disabled={triageMutation.isPending}
                            onClick={() =>
                              triageMutation.mutate({
                                findingId: finding.id,
                                verification_status: "DISMISSED",
                              })
                            }
                          >
                            Dismiss
                          </Button>
                        ) : null}
                        {finding.verification_status !== "OPEN" ? (
                          <Button
                            variant="secondary"
                            size="sm"
                            disabled={triageMutation.isPending}
                            onClick={() =>
                              triageMutation.mutate({
                                findingId: finding.id,
                                verification_status: "OPEN",
                              })
                            }
                          >
                            Reopen
                          </Button>
                        ) : null}
                      </div>
                    </div>

                    {finding.evidence_snippet_redacted ? (
                      <pre className="overflow-x-auto rounded border border-slate-800 bg-[#060b16] p-2.5 font-mono text-[11px] text-slate-300">
                        {finding.evidence_snippet_redacted}
                      </pre>
                    ) : null}

                    <div className="grid gap-2 sm:grid-cols-2">
                      <div>
                        <span className="font-medium text-slate-300">Explanation: </span>
                        <span className="text-slate-400">{finding.explanation}</span>
                      </div>
                      <div>
                        <span className="font-medium text-slate-300">Remediation: </span>
                        <span className="text-slate-400">{finding.remediation}</span>
                      </div>
                    </div>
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
