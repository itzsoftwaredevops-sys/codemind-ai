"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Download, FileDown, FileText } from "lucide-react";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
  StatusNotice,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { ApiClientError, apiClient } from "@/lib/api";

export default function RunReportsPage(): React.ReactElement {
  const params = useParams<{ runId: string }>();
  const runId = params.runId;
  const queryClient = useQueryClient();

  const [selectedReportId, setSelectedReportId] = React.useState<string | null>(null);
  const [notice, setNotice] = React.useState<{ tone: "success" | "error"; text: string } | null>(
    null
  );

  const runQuery = useQuery({
    queryKey: ["analysis-run", runId],
    queryFn: () => apiClient.getAnalysisRun(runId),
  });

  const reportsQuery = useQuery({
    queryKey: ["run-reports", runId],
    queryFn: () => apiClient.listRunReports(runId),
  });

  const reports = React.useMemo(() => reportsQuery.data ?? [], [reportsQuery.data]);

  React.useEffect(() => {
    if (!selectedReportId && reports.length > 0) {
      setSelectedReportId(reports[0]!.id);
    }
  }, [reports, selectedReportId]);

  const detailQuery = useQuery({
    queryKey: ["report-detail", selectedReportId],
    queryFn: () => apiClient.getReportDetail(selectedReportId!),
    enabled: Boolean(selectedReportId),
  });

  const generateMutation = useMutation({
    mutationFn: async (fmt: "WEB" | "MARKDOWN" | "PDF") => {
      const created = await apiClient.generateReport(runId, fmt);
      if (fmt === "PDF") {
        await apiClient.downloadReportArtifact(created.id, "pdf");
      } else if (fmt === "MARKDOWN") {
        await apiClient.downloadReportArtifact(created.id, "markdown");
      }
      return created;
    },
    onSuccess: (created) => {
      setSelectedReportId(created.id);
      setNotice({
        tone: "success",
        text: `Generated ${created.format} assessment report cleanly.`,
      });
      void queryClient.invalidateQueries({ queryKey: ["run-reports", runId] });
      void queryClient.invalidateQueries({ queryKey: ["report-detail", created.id] });
    },
    onError: (err) => {
      setNotice({
        tone: "error",
        text: err instanceof ApiClientError ? err.message : "Could not generate report.",
      });
    },
  });

  const projectId = runQuery.data?.project_id;
  const detail = detailQuery.data;
  const sections = detail?.summary_json.sections ?? [];

  return (
    <AppShell
      title="13-Section Engineering Assessment Report"
      subtitle="Comprehensive snapshot synthesis clearly distinguishing measured metrics from heuristic estimates"
      actions={
        <div className="flex flex-wrap items-center gap-2">
          {projectId ? (
            <Link href={`/projects/${projectId}/compare`}>
              <Button variant="outline" size="sm">
                Compare Runs
              </Button>
            </Link>
          ) : null}
          {projectId ? (
            <Link href={`/projects/${projectId}`}>
              <Button variant="outline" size="sm">
                <ArrowLeft className="h-3.5 w-3.5" />
                Back to Project
              </Button>
            </Link>
          ) : null}
        </div>
      }
    >
      <div className="space-y-6">
        {notice ? <StatusNotice tone={notice.tone} message={notice.text} /> : null}

        <Card>
          <CardContent className="flex flex-wrap items-center justify-between gap-4 py-4">
            <div>
              <p className="text-sm font-medium text-slate-100">
                {detail?.summary_json.title ?? "Executive Engineering Assessment"}
              </p>
              <p className="mt-1 text-xs text-slate-400">
                Verdict: {detail?.health_verdict ?? "Loading"} · {sections.length} structured
                sections
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={generateMutation.isPending}
                onClick={() => generateMutation.mutate("WEB")}
              >
                <FileText className="h-3.5 w-3.5" />
                Refresh Web Snapshot
              </Button>
              <Button
                variant="secondary"
                size="sm"
                disabled={generateMutation.isPending}
                onClick={() => generateMutation.mutate("MARKDOWN")}
              >
                <Download className="h-3.5 w-3.5" />
                Export Markdown (.md)
              </Button>
              <Button
                size="sm"
                disabled={generateMutation.isPending}
                onClick={() => generateMutation.mutate("PDF")}
              >
                <FileDown className="h-3.5 w-3.5" />
                Export PDF (.pdf)
              </Button>
            </div>
          </CardContent>
        </Card>

        {sections.length === 0 ? (
          <EmptyState
            icon={<FileText className="h-5 w-5" />}
            title="No report snapshot loaded"
            description="Click 'Refresh Web Snapshot' or export Markdown/PDF above to compile all 13 sections."
          />
        ) : (
          <div className="grid gap-6 lg:grid-cols-4">
            <Card className="lg:col-span-1">
              <CardHeader>
                <CardTitle className="text-sm">Sections Index</CardTitle>
                <CardDescription>13 Assessment Domains</CardDescription>
              </CardHeader>
              <CardContent className="space-y-1.5 text-xs">
                {sections.map((sec) => (
                  <a
                    key={sec.number}
                    href={`#section-${sec.number}`}
                    className="block rounded px-2 py-1.5 text-slate-300 transition-colors hover:bg-slate-800/70 hover:text-slate-100"
                  >
                    {sec.number}. {sec.title}
                  </a>
                ))}
                {reports.length > 0 ? (
                  <div className="mt-4 border-t border-slate-800 pt-3">
                    <p className="mb-2 font-semibold text-slate-400">Saved Report Artifacts</p>
                    <div className="space-y-1.5">
                      {reports.slice(0, 6).map((r) => (
                        <button
                          key={r.id}
                          type="button"
                          onClick={() => setSelectedReportId(r.id)}
                          className={`flex w-full items-center justify-between rounded border px-2 py-1 text-[11px] ${
                            selectedReportId === r.id
                              ? "border-blue-500/60 bg-blue-500/10 text-blue-200"
                              : "border-slate-800 text-slate-400"
                          }`}
                        >
                          <span>{r.format}</span>
                          <span>{new Date(r.created_at).toLocaleTimeString()}</span>
                        </button>
                      ))}
                    </div>
                  </div>
                ) : null}
              </CardContent>
            </Card>

            <div className="space-y-4 lg:col-span-3">
              {sections.map((sec) => (
                <Card key={sec.number} id={`section-${sec.number}`}>
                  <CardHeader className="flex flex-row items-start justify-between gap-4">
                    <div>
                      <CardTitle className="text-base">
                        {sec.number}. {sec.title}
                      </CardTitle>
                    </div>
                    <Badge
                      tone={
                        sec.classification.includes("MEASURED")
                          ? "green"
                          : sec.classification.includes("HEURISTIC")
                            ? "amber"
                            : "blue"
                      }
                    >
                      {sec.classification}
                    </Badge>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    <p className="text-sm text-slate-200">{sec.summary}</p>
                    <ul className="list-disc space-y-1 pl-5 text-xs text-slate-300">
                      {sec.highlights.map((h, idx) => (
                        <li key={idx}>{h}</li>
                      ))}
                    </ul>
                  </CardContent>
                </Card>
              ))}
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
