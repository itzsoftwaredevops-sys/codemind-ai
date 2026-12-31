"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Download, GitBranch, Lock, Search } from "lucide-react";
import {
  Badge,
  Button,
  buttonClasses,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  Select,
  Skeleton,
  StatusNotice,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { CodeEvidenceLink } from "@/components/code-evidence-link";
import { ApiClientError, apiClient } from "@/lib/api";

function methodTone(method: string): "success" | "info" | "warning" | "error" | "neutral" {
  if (method === "GET") return "success";
  if (method === "POST") return "info";
  if (method === "PATCH" || method === "PUT") return "warning";
  if (method === "DELETE") return "error";
  return "neutral";
}

export default function RunApiIntelligencePage(): React.ReactElement {
  const params = useParams<{ runId: string }>();
  const runId = params.runId;
  const [search, setSearch] = React.useState("");
  const [methodFilter, setMethodFilter] = React.useState("");
  const [exportError, setExportError] = React.useState<string | null>(null);

  const runQuery = useQuery({
    queryKey: ["analysis-run", runId],
    queryFn: () => apiClient.getAnalysisRun(runId),
    retry: false,
  });

  const apiQuery = useQuery({
    queryKey: ["run-api-endpoints", runId],
    queryFn: () => apiClient.getRunApiEndpoints(runId),
    retry: false,
  });

  if (apiQuery.error) {
    const err = apiQuery.error;
    return (
      <AppShell title="API Intelligence">
        <div className="space-y-4">
          <StatusNotice
            tone="error"
            title={err instanceof ApiClientError && err.status === 403 ? "Access Denied" : "Error"}
            message={err instanceof Error ? err.message : "Unable to load API endpoints."}
          />
          <Link href="/api-intelligence" className={buttonClasses({ variant: "outline", size: "sm" })}>
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to API Intelligence
          </Link>
        </div>
      </AppShell>
    );
  }

  const data = apiQuery.data;
  const repoId = runQuery.data?.repository_id;
  const currentPath = `/analysis/${runId}/api`;
  const q = search.trim().toLowerCase();
  const filtered = (data?.endpoints ?? []).filter((ep) => {
    if (methodFilter && ep.http_method !== methodFilter) return false;
    if (!q) return true;
    return `${ep.http_method} ${ep.route_path} ${ep.handler_name} ${ep.file_path}`
      .toLowerCase()
      .includes(q);
  });

  return (
    <AppShell
      title="API Intelligence"
      subtitle={`Run ${runId.slice(0, 8)} · Extracted routes, auth indicators, and OpenAPI/Markdown exports`}
      breadcrumbs={[
        { label: "API Docs", href: "/api-intelligence" },
        { label: `Run ${runId.slice(0, 8)}` },
      ]}
      actions={
        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            onClick={() =>
              apiClient.downloadApiDocs(runId, "openapi").catch((e) =>
                setExportError(e instanceof Error ? e.message : "Export failed")
              )
            }
          >
            <Download className="h-3.5 w-3.5" aria-hidden="true" />
            Export OpenAPI
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() =>
              apiClient.downloadApiDocs(runId, "markdown").catch((e) =>
                setExportError(e instanceof Error ? e.message : "Export failed")
              )
            }
          >
            <Download className="h-3.5 w-3.5" aria-hidden="true" />
            Export Markdown
          </Button>
          {repoId ? (
            <Link href={`/repositories/${repoId}?run_id=${runId}`} className={buttonClasses({ variant: "outline", size: "sm" })}>
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Explorer
            </Link>
          ) : null}
        </div>
      }
    >
      {apiQuery.isLoading || !data ? (
        <Skeleton className="h-96 w-full" />
      ) : (
        <div className="space-y-5">
          {exportError ? <StatusNotice tone="error" message={exportError} /> : null}

          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <GitBranch className="h-4 w-4 text-[#EFC575]" aria-hidden="true" />
                    Discovered HTTP Endpoints ({filtered.length})
                  </CardTitle>
                  <CardDescription className="text-xs">
                    Statically extracted from FastAPI, Flask, Django, Express, NestJS, and Next.js.
                  </CardDescription>
                </div>
                <div className="flex flex-wrap gap-2">
                  <div className="relative w-48">
                    <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-[#686B73]" aria-hidden="true" />
                    <Input
                      className="pl-8 text-xs"
                      placeholder="Filter routes..."
                      value={search}
                      onChange={(e) => setSearch(e.target.value)}
                    />
                  </div>
                  <Select
                    aria-label="Filter by HTTP method"
                    value={methodFilter}
                    onChange={(e) => setMethodFilter(e.target.value)}
                    className="text-xs"
                  >
                    <option value="">All methods</option>
                    <option value="GET">GET</option>
                    <option value="POST">POST</option>
                    <option value="PUT">PUT</option>
                    <option value="PATCH">PATCH</option>
                    <option value="DELETE">DELETE</option>
                  </Select>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              {filtered.length === 0 ? (
                <p className="text-xs text-[#B0B3BC]">
                  No supported HTTP route definitions match this filter.
                </p>
              ) : (
                filtered.map((ep) => (
                  <div
                    key={ep.id}
                    className="space-y-2 rounded-[8px] border border-[#2C2D30] bg-[#0C0D0F] p-4 text-xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge tone={methodTone(ep.http_method)}>{ep.http_method}</Badge>
                        <span className="font-mono text-sm font-semibold text-[#F5F4EF]">
                          {ep.route_path}
                        </span>
                        <Badge tone="neutral">{ep.handler_name}</Badge>
                      </div>
                      <div className="flex flex-wrap items-center gap-2 tabular-nums">
                        {ep.auth_detected ? (
                          <Badge tone="success">
                            <Lock className="h-3 w-3" aria-hidden="true" />
                            Auth Detected
                          </Badge>
                        ) : (
                          <Badge tone="neutral">Auth Unknown / None</Badge>
                        )}
                        <Badge tone="gold">
                          {Math.round(ep.confidence * 100)}% conf
                        </Badge>
                      </div>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <CodeEvidenceLink
                        repositoryId={repoId}
                        runId={runId}
                        filePath={ep.file_path}
                        startLine={ep.line_number}
                        fromPath={currentPath}
                      />
                      <span className="font-mono text-[11px] text-[#686B73]">
                        {ep.extraction_source}
                      </span>
                    </div>
                    {Object.keys(ep.request_schema).length > 0 ||
                    Object.keys(ep.response_schema).length > 0 ? (
                      <div className="grid gap-2 pt-1 font-mono text-[11px] text-[#B0B3BC] sm:grid-cols-2">
                        {Object.keys(ep.request_schema).length > 0 ? (
                          <div className="rounded-[6px] border border-[#2C2D30] bg-[#070708] p-2">
                            Request: {JSON.stringify(ep.request_schema)}
                          </div>
                        ) : null}
                        {Object.keys(ep.response_schema).length > 0 ? (
                          <div className="rounded-[6px] border border-[#2C2D30] bg-[#070708] p-2">
                            Response: {JSON.stringify(ep.response_schema)}
                          </div>
                        ) : null}
                      </div>
                    ) : null}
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
