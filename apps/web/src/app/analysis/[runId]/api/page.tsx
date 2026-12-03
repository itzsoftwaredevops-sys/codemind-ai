"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Download, GitBranch, Lock } from "lucide-react";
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

function methodTone(method: string): "green" | "blue" | "amber" | "red" | "neutral" {
  if (method === "GET") return "green";
  if (method === "POST") return "blue";
  if (method === "PATCH" || method === "PUT") return "amber";
  if (method === "DELETE") return "red";
  return "neutral";
}

export default function RunApiIntelligencePage(): React.ReactElement {
  const params = useParams<{ runId: string }>();
  const runId = params.runId;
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
          <Link href="/api-intelligence">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-4 w-4" />
              Back to API Intelligence
            </Button>
          </Link>
        </div>
      </AppShell>
    );
  }

  const data = apiQuery.data;

  return (
    <AppShell
      title="API Intelligence"
      subtitle={`Analysis Run ${runId.slice(0, 8)} — Extracted routes, auth indicators, and OpenAPI/Markdown exports`}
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
            <Download className="h-3.5 w-3.5" />
            Export OpenAPI
          </Button>
          <Button
            variant="secondary"
            size="sm"
            onClick={() =>
              apiClient.downloadApiDocs(runId, "markdown").catch((e) =>
                setExportError(e instanceof Error ? e.message : "Export failed")
              )
            }
          >
            <Download className="h-3.5 w-3.5" />
            Export Markdown
          </Button>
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
      {apiQuery.isLoading || !data ? (
        <p className="text-sm text-slate-400">Loading extracted API endpoints...</p>
      ) : (
        <div className="space-y-6">
          {exportError ? <StatusNotice tone="error" message={exportError} /> : null}

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <GitBranch className="h-4 w-4 text-blue-400" />
                Discovered HTTP Endpoints ({data.endpoints.length})
              </CardTitle>
              <CardDescription>
                Extracted statically from FastAPI, Flask, Django, Express, NestJS, and Next.js
                routes with confidence scores.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              {data.endpoints.length === 0 ? (
                <p className="text-xs text-slate-400">
                  No supported HTTP route definitions were detected in this repository.
                </p>
              ) : (
                data.endpoints.map((ep) => (
                  <div
                    key={ep.id}
                    className="space-y-2 rounded-md border border-slate-800 bg-slate-950/60 p-4 text-xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge tone={methodTone(ep.http_method)}>{ep.http_method}</Badge>
                        <span className="font-mono text-sm font-semibold text-slate-100">
                          {ep.route_path}
                        </span>
                        <Badge tone="neutral">{ep.handler_name}</Badge>
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        {ep.auth_detected ? (
                          <Badge tone="green">
                            <Lock className="mr-1 h-3 w-3" />
                            Auth Detected
                          </Badge>
                        ) : (
                          <Badge tone="neutral">No Auth Detected</Badge>
                        )}
                        <Badge tone="blue">
                          Confidence: {Math.round(ep.confidence * 100)}%
                        </Badge>
                      </div>
                    </div>
                    <p className="font-mono text-[11px] text-slate-400">
                      {ep.file_path}:{ep.line_number} · {ep.extraction_source}
                    </p>
                    {Object.keys(ep.request_schema).length > 0 ||
                    Object.keys(ep.response_schema).length > 0 ? (
                      <div className="grid gap-2 pt-1 font-mono text-[11px] text-slate-300 sm:grid-cols-2">
                        {Object.keys(ep.request_schema).length > 0 ? (
                          <div className="rounded border border-slate-800 bg-[#060b16] p-2">
                            Request: {JSON.stringify(ep.request_schema)}
                          </div>
                        ) : null}
                        {Object.keys(ep.response_schema).length > 0 ? (
                          <div className="rounded border border-slate-800 bg-[#060b16] p-2">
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
