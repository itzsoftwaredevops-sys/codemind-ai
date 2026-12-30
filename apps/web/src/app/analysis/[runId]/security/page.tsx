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
import { CodeEvidenceLink } from "@/components/code-evidence-link";
import { ApiClientError, apiClient } from "@/lib/api";

function severityTone(sev: string): "error" | "warning" | "info" | "neutral" {
  if (sev === "CRITICAL" || sev === "HIGH") return "error";
  if (sev === "MEDIUM") return "warning";
  if (sev === "LOW") return "info";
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
      <AppShell title="Security">
        <div className="space-y-4">
          <StatusNotice
            tone="error"
            title={err instanceof ApiClientError && err.status === 403 ? "Access Denied" : "Error"}
            message={err instanceof Error ? err.message : "Unable to load security scan."}
          />
          <Link href="/security" className={buttonClasses({ variant: "outline", size: "sm" })}>
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to Security
          </Link>
        </div>
      </AppShell>
    );
  }

  const data = secQuery.data;
  const repoId = runQuery.data?.repository_id;
  const currentPath = `/analysis/${runId}/security`;
  const incompleteScanners = (data?.scanners ?? []).filter((sc) => sc.status !== "EXECUTED");

  return (
    <AppShell
      title="Security Intelligence"
      subtitle={`Run ${runId.slice(0, 8)} · Scanner coverage, redacted evidence, and finding triage`}
      breadcrumbs={[
        { label: "Security", href: "/security" },
        { label: `Run ${runId.slice(0, 8)}` },
      ]}
      actions={
        <div className="flex flex-wrap items-center gap-2">
          <Link href={`/analysis/${runId}/technical-debt`} className={buttonClasses({ variant: "secondary", size: "sm" })}>
            Technical Debt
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
      {secQuery.isLoading || !data ? (
        <Skeleton className="h-96 w-full" />
      ) : (
        <div className="space-y-5">
          {triageError ? <StatusNotice tone="error" message={triageError} /> : null}

          {incompleteScanners.length > 0 ? (
            <StatusNotice
              tone="warning"
              title="Partial scanner coverage"
              message={`${incompleteScanners
                .map((s) => `${s.scanner} (${s.status})`)
                .join(", ")} did not execute in this environment. Missing coverage is never treated as zero findings.`}
            />
          ) : null}

          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm">Scanner Execution Coverage</CardTitle>
              <CardDescription className="text-xs">
                Execution status reported honestly per adapter (`shell=False`, bounded timeout).
              </CardDescription>
            </CardHeader>
            <CardContent className="grid gap-3 md:grid-cols-3">
              {data.scanners.map((sc) => (
                <div
                  key={sc.scanner}
                  className="space-y-1.5 rounded-[8px] border border-[#2C2D30] bg-[#0C0D0F] p-3 text-xs"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-[#F5F4EF]">{sc.scanner}</span>
                    <Badge tone={sc.status === "EXECUTED" ? "success" : "warning"}>
                      {sc.status}
                    </Badge>
                  </div>
                  <p className="text-[#B0B3BC]">{sc.detail}</p>
                </div>
              ))}
            </CardContent>
          </Card>

          <div className="grid gap-3 sm:grid-cols-5 tabular-nums">
            {["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFORMATIONAL"].map((sev) => (
              <Card key={sev}>
                <CardHeader className="p-4">
                  <CardDescription className="text-[11px]">{sev}</CardDescription>
                  <CardTitle className="text-2xl">{data.severity_counts[sev] ?? 0}</CardTitle>
                </CardHeader>
              </Card>
            ))}
          </div>

          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <ShieldAlert className="h-4 w-4 text-[#FF8989]" aria-hidden="true" />
                    Findings ({data.findings.length})
                  </CardTitle>
                  <CardDescription className="text-xs">
                    Sensitive literals are redacted prior to persistence and display.
                  </CardDescription>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Select
                    aria-label="Filter by severity"
                    value={severityFilter}
                    onChange={(e) => setSeverityFilter(e.target.value)}
                    className="text-xs"
                  >
                    <option value="">All severities</option>
                    <option value="CRITICAL">CRITICAL</option>
                    <option value="HIGH">HIGH</option>
                    <option value="MEDIUM">MEDIUM</option>
                    <option value="LOW">LOW</option>
                    <option value="INFORMATIONAL">INFORMATIONAL</option>
                  </Select>
                  <Select
                    aria-label="Filter by triage status"
                    value={statusFilter}
                    onChange={(e) => setStatusFilter(e.target.value)}
                    className="text-xs"
                  >
                    <option value="">All statuses</option>
                    <option value="OPEN">OPEN</option>
                    <option value="FALSE_POSITIVE">FALSE_POSITIVE</option>
                    <option value="DISMISSED">DISMISSED</option>
                    <option value="RESOLVED">RESOLVED</option>
                  </Select>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              {data.findings.length === 0 ? (
                <p className="text-xs text-[#B0B3BC]">
                  {incompleteScanners.length > 0
                    ? "No findings recorded by executed scanners. Run unavailable scanners in Linux/Docker CI before assuming zero risk."
                    : "No findings match the current filter across all executed scanners."}
                </p>
              ) : (
                data.findings.map((finding) => (
                  <div
                    key={finding.id}
                    className="space-y-3 rounded-[8px] border border-[#2C2D30] bg-[#0C0D0F] p-4 text-xs"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="space-y-1.5">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Badge tone={severityTone(finding.severity)}>{finding.severity}</Badge>
                          <Badge tone="neutral">Conf: {finding.confidence}</Badge>
                          <Badge tone="info">{finding.detection_source}</Badge>
                          <Badge
                            tone={finding.verification_status === "OPEN" ? "warning" : "success"}
                          >
                            {finding.verification_status}
                          </Badge>
                        </div>
                        <h4 className="text-sm font-semibold text-[#F5F4EF]">{finding.title}</h4>
                        <div className="flex flex-wrap items-center gap-2">
                          <CodeEvidenceLink
                            repositoryId={repoId}
                            runId={runId}
                            filePath={finding.file_path}
                            startLine={finding.start_line}
                            fromPath={currentPath}
                          />
                          <span className="font-mono text-[11px] text-[#686B73]">
                            {finding.rule_id}
                          </span>
                        </div>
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
                      <pre className="overflow-x-auto rounded-[6px] border border-[#2C2D30] bg-[#070708] p-2.5 font-mono text-[11px] text-[#D7D8DC]">
                        {finding.evidence_snippet_redacted}
                      </pre>
                    ) : null}

                    <div className="grid gap-3 sm:grid-cols-2">
                      <div>
                        <span className="font-medium text-[#F5F4EF]">Explanation: </span>
                        <span className="text-[#B0B3BC]">{finding.explanation}</span>
                      </div>
                      <div>
                        <span className="font-medium text-[#F5F4EF]">Remediation: </span>
                        <span className="text-[#B0B3BC]">{finding.remediation}</span>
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
