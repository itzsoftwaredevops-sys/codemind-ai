"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Boxes, Search } from "lucide-react";
import type { ArchitectureNode } from "@codemind/shared";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  StatusNotice,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { ArchitectureFlowCanvas } from "@/components/architecture-flow";
import { ApiClientError, apiClient } from "@/lib/api";

export default function RunArchitecturePage(): React.ReactElement {
  const params = useParams<{ runId: string }>();
  const runId = params.runId;

  const [layerFilter, setLayerFilter] = React.useState("");
  const [typeFilter, setTypeFilter] = React.useState("");
  const [searchTerm, setSearchTerm] = React.useState("");
  const [selectedNode, setSelectedNode] = React.useState<ArchitectureNode | null>(null);

  const runQuery = useQuery({
    queryKey: ["analysis-run", runId],
    queryFn: () => apiClient.getAnalysisRun(runId),
    retry: false,
  });

  const archQuery = useQuery({
    queryKey: ["run-architecture", runId, typeFilter, layerFilter],
    queryFn: () =>
      apiClient.getRunArchitecture(runId, {
        node_type: typeFilter || undefined,
        layer: layerFilter || undefined,
      }),
    retry: false,
  });

  if (archQuery.error) {
    const err = archQuery.error;
    return (
      <AppShell title="Architecture Intelligence">
        <div className="space-y-4">
          <StatusNotice
            tone="error"
            title={err instanceof ApiClientError && err.status === 403 ? "Access Denied" : "Error"}
            message={err instanceof Error ? err.message : "Unable to load architecture graph."}
          />
          <Link href="/architecture">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-4 w-4" />
              Back to Architecture
            </Button>
          </Link>
        </div>
      </AppShell>
    );
  }

  const data = archQuery.data;
  const visibleNodes = (data?.nodes ?? []).filter((n) =>
    searchTerm.trim()
      ? n.qualified_name.toLowerCase().includes(searchTerm.trim().toLowerCase())
      : true
  );
  const visibleIds = new Set(visibleNodes.map((n) => n.id));
  const visibleEdges = (data?.edges ?? []).filter(
    (e) => visibleIds.has(e.source_node_id) && visibleIds.has(e.target_node_id)
  );
  const nodeLookup = new Map((data?.nodes ?? []).map((n) => [n.id, n]));

  const outgoingEdges = selectedNode
    ? visibleEdges.filter((e) => e.source_node_id === selectedNode.id)
    : [];
  const incomingEdges = selectedNode
    ? visibleEdges.filter((e) => e.target_node_id === selectedNode.id)
    : [];

  return (
    <AppShell
      title="Architecture Intelligence"
      subtitle={`Analysis Run ${runId.slice(0, 8)} — Interactive React Flow module & layer graph`}
      actions={
        <div className="flex items-center gap-2">
          <Link href={`/analysis/${runId}/api`}>
            <Button variant="secondary" size="sm">
              API Docs
            </Button>
          </Link>
          <Link href={`/analysis/${runId}/database`}>
            <Button variant="secondary" size="sm">
              DB Schema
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
      {archQuery.isLoading || !data ? (
        <p className="text-sm text-slate-400">Loading architecture graph...</p>
      ) : (
        <div className="space-y-6">
          <Card>
            <CardContent className="flex flex-wrap items-center justify-between gap-3 p-4">
              <div className="flex flex-wrap items-center gap-2">
                <div className="relative w-56">
                  <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-slate-500" />
                  <Input
                    className="pl-8 text-xs"
                    placeholder="Search module or file..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                  />
                </div>
                <select
                  value={layerFilter}
                  onChange={(e) => setLayerFilter(e.target.value)}
                  className="h-9 rounded-md border border-slate-700 bg-slate-950 px-2.5 text-xs text-slate-200"
                >
                  <option value="">All layers</option>
                  {Object.keys(data.layer_counts).map((l) => (
                    <option key={l} value={l}>
                      {l} ({data.layer_counts[l]})
                    </option>
                  ))}
                </select>
                <select
                  value={typeFilter}
                  onChange={(e) => setTypeFilter(e.target.value)}
                  className="h-9 rounded-md border border-slate-700 bg-slate-950 px-2.5 text-xs text-slate-200"
                >
                  <option value="">All node types</option>
                  {Object.keys(data.node_type_counts).map((t) => (
                    <option key={t} value={t}>
                      {t} ({data.node_type_counts[t]})
                    </option>
                  ))}
                </select>
              </div>
              <div className="flex items-center gap-2 text-xs text-slate-400">
                <Badge tone="blue">{visibleNodes.length} nodes</Badge>
                <Badge tone="neutral">{visibleEdges.length} evidence edges</Badge>
              </div>
            </CardContent>
          </Card>

          <div className="grid gap-6 lg:grid-cols-12">
            <div className="lg:col-span-8">
              <ArchitectureFlowCanvas
                archNodes={visibleNodes}
                archEdges={visibleEdges}
                selectedNodeId={selectedNode?.id ?? null}
                onSelectNode={(n) => setSelectedNode(n)}
              />
            </div>

            <Card className="lg:col-span-4">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Boxes className="h-4 w-4 text-blue-400" />
                  Module Inspector
                </CardTitle>
                <CardDescription>
                  Click any node in the diagram to inspect extracted AST evidence.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4 text-xs">
                {!selectedNode ? (
                  <p className="text-slate-500">No module selected.</p>
                ) : (
                  <>
                    <div className="space-y-1.5">
                      <p className="font-mono font-semibold text-slate-100">
                        {selectedNode.qualified_name}
                      </p>
                      <div className="flex flex-wrap gap-1.5">
                        <Badge tone="blue">{selectedNode.node_type}</Badge>
                        <Badge tone="violet">{selectedNode.layer}</Badge>
                        <Badge tone="green">{selectedNode.evidence_source}</Badge>
                      </div>
                    </div>

                    <div className="rounded border border-slate-800 bg-slate-950/60 p-3 space-y-1">
                      <p>Language: {String(selectedNode.node_metadata?.language ?? "Unknown")}</p>
                      <p>Symbols: {String(selectedNode.node_metadata?.symbol_count ?? 0)}</p>
                      <p>LOC: {String(selectedNode.node_metadata?.loc ?? 0)}</p>
                    </div>

                    <div>
                      <p className="mb-1.5 font-medium text-slate-300">
                        Outgoing Dependencies ({outgoingEdges.length})
                      </p>
                      {outgoingEdges.length === 0 ? (
                        <p className="text-slate-500">None</p>
                      ) : (
                        <ul className="space-y-1 font-mono text-[11px] text-slate-300">
                          {outgoingEdges.map((edge) => (
                            <li key={edge.id}>
                              → {nodeLookup.get(edge.target_node_id)?.name ?? "target"} (line{" "}
                              {edge.evidence_line})
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>

                    <div>
                      <p className="mb-1.5 font-medium text-slate-300">
                        Incoming Dependents ({incomingEdges.length})
                      </p>
                      {incomingEdges.length === 0 ? (
                        <p className="text-slate-500">None</p>
                      ) : (
                        <ul className="space-y-1 font-mono text-[11px] text-slate-300">
                          {incomingEdges.map((edge) => (
                            <li key={edge.id}>
                              ← {edge.evidence_file}:{edge.evidence_line}
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>
                  </>
                )}
              </CardContent>
            </Card>
          </div>
        </div>
      )}
    </AppShell>
  );
}
