"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Download, FileDown, FileText } from "lucide-react";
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
      title="Assessment Reports"
      subtitle={`Run ${runId.slice(0, 8)} · 13-section editorial document, Markdown & white-page PDF exports`}
      breadcrumbs={[
        { label: "Reports", href: "/reports" },
        { label: `Run ${runId.slice(0, 8)}` },
      ]}
      actions={
        <div className="flex flex-wrap items-center gap-2">
          {projectId ? (
            <>
              <Link
                href={`/projects/${projectId}/compare`}
                className={buttonClasses({ variant: "outline", size: "sm" })}
              >
                Compare Runs
              </Link>
              <Link
                href={`/projects/${projectId}`}
                className={buttonClasses({ variant: "outline", size: "sm" })}
              >
                <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
                Back to Project
              </Link>
            </>
          ) : null}
        </div>
      }
    >
      <div className="space-y-5">
        {notice ? <StatusNotice tone={notice.tone} message={notice.text} /> : null}

        <Card>
          <CardContent className="flex flex-wrap items-center justify-between gap-4 py-4">
            <div className="space-y-1">
              <p className="text-sm font-semibold text-[#F5F4EF]">
                {detail?.summary_json.title ?? "Executive Engineering Assessment"}
              </p>
              <p className="text-xs text-[#B0B3BC] tabular-nums">
                Verdict: <span className="text-[#EFC575]">{detail?.health_verdict ?? "Loading"}</span> ·{" "}
                {sections.length} structured sections
                {detail?.summary_json.repository_name
                  ? ` · ${detail.summary_json.repository_name}`
                  : ""}
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={generateMutation.isPending}
                onClick={() => generateMutation.mutate("WEB")}
              >
                <FileText className="h-3.5 w-3.5" aria-hidden="true" />
                Refresh Web Snapshot
              </Button>
              <Button
                variant="secondary"
                size="sm"
                disabled={generateMutation.isPending}
                onClick={() => generateMutation.mutate("MARKDOWN")}
              >
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                Export Markdown (.md)
              </Button>
              <Button
                size="sm"
                disabled={generateMutation.isPending}
                onClick={() => generateMutation.mutate("PDF")}
              >
                <FileDown className="h-3.5 w-3.5" aria-hidden="true" />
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
            <Card className="h-fit lg:sticky lg:top-20 lg:col-span-1">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm">Sections Index</CardTitle>
                <CardDescription className="text-xs">13 Assessment Domains</CardDescription>
              </CardHeader>
              <CardContent className="space-y-1 text-xs">
                {sections.map((sec) => (
                  <a
                    key={sec.number}
                    href={`#section-${sec.number}`}
                    className="block rounded-[5px] px-2 py-1.5 text-[#B0B3BC] transition-colors hover:bg-[#1B1D21] hover:text-[#F5F4EF]"
                  >
                    <span className="mr-1.5 font-mono text-[#EFC575]">{sec.number}.</span>
                    {sec.title}
                  </a>
                ))}
                {reports.length > 0 ? (
                  <div className="mt-4 border-t border-[#2C2D30] pt-3">
                    <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-[#B0B3BC]">
                      Saved Artifacts
                    </p>
                    <div className="space-y-1.5">
                      {reports.slice(0, 6).map((r) => (
                        <button
                          key={r.id}
                          type="button"
                          onClick={() => setSelectedReportId(r.id)}
                          className={`flex w-full items-center justify-between rounded-[6px] border px-2.5 py-1.5 text-[11px] tabular-nums ${
                            selectedReportId === r.id
                              ? "border-[#EFC575] bg-[#28231A] text-[#F5F4EF]"
                              : "border-[#2C2D30] text-[#B0B3BC] hover:border-[#686B73]"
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
                  <CardHeader className="flex flex-row flex-wrap items-start justify-between gap-4 border-b border-[#2C2D30] pb-3.5">
                    <CardTitle className="text-base">
                      <span className="mr-2 font-mono text-[#EFC575]">{sec.number}.</span>
                      {sec.title}
                    </CardTitle>
                    <Badge
                      tone={
                        sec.classification.includes("MEASURED")
                          ? "success"
                          : sec.classification.includes("HEURISTIC")
                            ? "warning"
                            : "gold"
                      }
                    >
                      {sec.classification}
                    </Badge>
                  </CardHeader>
                  <CardContent className="space-y-3 pt-4">
                    <p className="max-w-[75ch] text-sm leading-relaxed text-[#F5F4EF]">
                      {sec.summary}
                    </p>
                    <ul className="list-disc space-y-1.5 pl-5 text-xs leading-relaxed text-[#B0B3BC]">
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
