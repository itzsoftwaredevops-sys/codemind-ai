"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Bot, Boxes, RotateCcw, Search } from "lucide-react";
import type { ArchitectureEdge, ArchitectureNode } from "@codemind/shared";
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
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRow,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { ArchitectureFlowCanvas } from "@/components/architecture-flow";
import { CodeEvidenceLink } from "@/components/code-evidence-link";
import { ApiClientError, apiClient } from "@/lib/api";

type ViewMode = "map" | "modules" | "relationships";

export default function RunArchitecturePage(): React.ReactElement {
  const params = useParams<{ runId: string }>();
  const runId = params.runId;

  const [viewMode, setViewMode] = React.useState<ViewMode>("map");
  const [layerFilter, setLayerFilter] = React.useState("");
  const [typeFilter, setTypeFilter] = React.useState("");
  const [searchTerm, setSearchTerm] = React.useState("");
  const [selectedNode, setSelectedNode] = React.useState<ArchitectureNode | null>(null);
  const [selectedEdge, setSelectedEdge] = React.useState<ArchitectureEdge | null>(null);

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
          <Link href="/architecture" className={buttonClasses({ variant: "outline", size: "sm" })}>
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to Architecture
          </Link>
        </div>
      </AppShell>
    );
  }

  const data = archQuery.data;
  const run = runQuery.data;
  const repoId = run?.repository_id;
  const currentPath = `/analysis/${runId}/architecture`;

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
      title="Architecture"
      subtitle={`Run ${runId.slice(0, 8)}${run ? ` · ${run.status}` : ""} · Measured AST modules & directed relationships`}
      breadcrumbs={[
        { label: "Architecture", href: "/architecture" },
        ...(run ? [{ label: `Project`, href: `/projects/${run.project_id}` }] : []),
        { label: `Run ${runId.slice(0, 8)}` },
      ]}
      actions={
        <div className="flex flex-wrap items-center gap-2">
          <Link href={`/analysis/${runId}/dependencies`} className={buttonClasses({ variant: "secondary", size: "sm" })}>
            Dependencies
          </Link>
          <Link href={`/analysis/${runId}/api`} className={buttonClasses({ variant: "outline", size: "sm" })}>
            API Docs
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
      {archQuery.isLoading || !data ? (
        <div className="space-y-4">
          <Skeleton className="h-14 w-full" />
          <div className="grid gap-4 lg:grid-cols-12">
            <Skeleton className="h-[540px] lg:col-span-8" />
            <Skeleton className="h-[540px] lg:col-span-4" />
          </div>
        </div>
      ) : (
        <div className="space-y-5">
          {/* Toolbar & View Switcher */}
          <Card>
            <CardContent className="flex flex-wrap items-center justify-between gap-3 p-3.5">
              <div className="flex flex-wrap items-center gap-2">
                <div className="inline-flex rounded-[7px] border border-[#2C2D30] bg-[#0C0D0F] p-0.5" role="tablist" aria-label="Architecture view mode">
                  {(["map", "modules", "relationships"] as ViewMode[]).map((mode) => (
                    <button
                      key={mode}
                      type="button"
                      role="tab"
                      aria-selected={viewMode === mode}
                      onClick={() => setViewMode(mode)}
                      className={`rounded-[5px] px-3 py-1 text-xs font-medium capitalize transition-colors ${
                        viewMode === mode
                          ? "bg-[#28231A] text-[#EFC575]"
                          : "text-[#B0B3BC] hover:text-[#F5F4EF]"
                      }`}
                    >
                      {mode}
                    </button>
                  ))}
                </div>

                <div className="relative w-52">
                  <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-[#686B73]" aria-hidden="true" />
                  <Input
                    className="pl-8 text-xs"
                    placeholder="Filter modules..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                  />
                </div>

                <Select
                  aria-label="Filter by layer"
                  value={layerFilter}
                  onChange={(e) => setLayerFilter(e.target.value)}
                  className="text-xs"
                >
                  <option value="">All layers</option>
                  {Object.keys(data.layer_counts).map((l) => (
                    <option key={l} value={l}>
                      {l} ({data.layer_counts[l]})
                    </option>
                  ))}
                </Select>

                <Select
                  aria-label="Filter by node type"
                  value={typeFilter}
                  onChange={(e) => setTypeFilter(e.target.value)}
                  className="text-xs"
                >
                  <option value="">All types</option>
                  {Object.keys(data.node_type_counts).map((t) => (
                    <option key={t} value={t}>
                      {t} ({data.node_type_counts[t]})
                    </option>
                  ))}
                </Select>

                {layerFilter || typeFilter || searchTerm || selectedNode || selectedEdge ? (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => {
                      setLayerFilter("");
                      setTypeFilter("");
                      setSearchTerm("");
                      setSelectedNode(null);
                      setSelectedEdge(null);
                    }}
                  >
                    <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                    Reset
                  </Button>
                ) : null}
              </div>

              <div className="flex items-center gap-2">
                <Badge tone="gold">{visibleNodes.length} modules</Badge>
                <Badge tone="neutral">{visibleEdges.length} relationships</Badge>
              </div>
            </CardContent>
          </Card>

          {viewMode === "modules" ? (
            <Table>
              <TableHead>
                <TableRow>
                  <TableHeaderCell>Module Path</TableHeaderCell>
                  <TableHeaderCell>Type</TableHeaderCell>
                  <TableHeaderCell>Layer</TableHeaderCell>
                  <TableHeaderCell>Source</TableHeaderCell>
                  <TableHeaderCell>Actions</TableHeaderCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {visibleNodes.map((n) => (
                  <TableRow
                    key={n.id}
                    onClick={() => {
                      setSelectedEdge(null);
                      setSelectedNode(n);
                      setViewMode("map");
                    }}
                  >
                    <TableCell className="font-mono text-[#F5F4EF]">{n.qualified_name}</TableCell>
                    <TableCell><Badge tone="info">{n.node_type}</Badge></TableCell>
                    <TableCell><Badge tone="neutral">{n.layer}</Badge></TableCell>
                    <TableCell><Badge tone="success">{n.evidence_source}</Badge></TableCell>
                    <TableCell>
                      <CodeEvidenceLink
                        repositoryId={repoId}
                        runId={runId}
                        filePath={n.qualified_name}
                        fromPath={currentPath}
                        label="Open"
                      />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          ) : viewMode === "relationships" ? (
            <Table>
              <TableHead>
                <TableRow>
                  <TableHeaderCell>Source</TableHeaderCell>
                  <TableHeaderCell>Target</TableHeaderCell>
                  <TableHeaderCell>Relationship</TableHeaderCell>
                  <TableHeaderCell>Basis</TableHeaderCell>
                  <TableHeaderCell>Evidence</TableHeaderCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {visibleEdges.map((edge) => (
                  <TableRow key={edge.id}>
                    <TableCell className="font-mono">
                      {nodeLookup.get(edge.source_node_id)?.qualified_name ?? edge.evidence_file}
                    </TableCell>
                    <TableCell className="font-mono">
                      {nodeLookup.get(edge.target_node_id)?.qualified_name ?? "target"}
                    </TableCell>
                    <TableCell><Badge tone="gold">{edge.edge_type}</Badge></TableCell>
                    <TableCell>
                      <Badge tone={edge.is_inferred ? "warning" : "success"}>
                        {edge.is_inferred ? "INFERRED" : "MEASURED"}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <CodeEvidenceLink
                        repositoryId={repoId}
                        runId={runId}
                        filePath={edge.evidence_file}
                        startLine={edge.evidence_line}
                        fromPath={currentPath}
                      />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          ) : (
            <div className="grid gap-5 lg:grid-cols-12">
              <div className="lg:col-span-8">
                <ArchitectureFlowCanvas
                  archNodes={visibleNodes}
                  archEdges={visibleEdges}
                  selectedNodeId={selectedNode?.id ?? null}
                  selectedEdgeId={selectedEdge?.id ?? null}
                  onSelectNode={(n) => {
                    setSelectedEdge(null);
                    setSelectedNode(n);
                  }}
                  onSelectEdge={(e) => {
                    setSelectedNode(null);
                    setSelectedEdge(e);
                  }}
                />
              </div>

              <Card className="lg:col-span-4">
                <CardHeader className="border-b border-[#2C2D30] pb-4">
                  <CardTitle className="flex items-center gap-2 text-sm">
                    <Boxes className="h-4 w-4 text-[#EFC575]" aria-hidden="true" />
                    {selectedEdge ? "Relationship Inspector" : "Module Inspector"}
                  </CardTitle>
                  <CardDescription className="text-xs">
                    Select any node or edge to trace dependencies directly to source.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4 pt-4 text-xs">
                  {selectedEdge ? (
                    <div className="space-y-3">
                      <div className="flex flex-wrap gap-1.5">
                        <Badge tone="gold">{selectedEdge.edge_type}</Badge>
                        <Badge tone={selectedEdge.is_inferred ? "warning" : "success"}>
                          {selectedEdge.is_inferred ? "INFERRED" : "MEASURED"}
                        </Badge>
                      </div>
                      <p className="font-mono text-[#F5F4EF]">
                        {nodeLookup.get(selectedEdge.source_node_id)?.name ?? selectedEdge.evidence_file}{" "}
                        <span className="text-[#EFC575]">→</span>{" "}
                        {nodeLookup.get(selectedEdge.target_node_id)?.name ?? "target"}
                      </p>
                      <CodeEvidenceLink
                        repositoryId={repoId}
                        runId={runId}
                        filePath={selectedEdge.evidence_file}
                        startLine={selectedEdge.evidence_line}
                        fromPath={currentPath}
                      />
                    </div>
                  ) : !selectedNode ? (
                    <p className="text-[#B0B3BC]">
                      No module selected. Click a node in the diagram or switch to the{" "}
                      <button
                        type="button"
                        onClick={() => setViewMode("modules")}
                        className="text-[#EFC575] underline"
                      >
                        Modules table
                      </button>{" "}
                      for keyboard navigation.
                    </p>
                  ) : (
                    <>
                      <div className="space-y-2">
                        <p className="break-all font-mono text-xs font-semibold text-[#F5F4EF]">
                          {selectedNode.qualified_name}
                        </p>
                        <div className="flex flex-wrap gap-1.5">
                          <Badge tone="gold">{selectedNode.node_type}</Badge>
                          <Badge tone="neutral">{selectedNode.layer}</Badge>
                          <Badge tone="success">{selectedNode.evidence_source}</Badge>
                        </div>
                      </div>

                      <div className="grid grid-cols-3 gap-2 rounded-[8px] border border-[#2C2D30] bg-[#0C0D0F] p-3 text-center tabular-nums">
                        <div>
                          <p className="text-[10px] text-[#B0B3BC]">Language</p>
                          <p className="mt-0.5 font-mono font-medium text-[#F5F4EF]">
                            {String(selectedNode.node_metadata?.language ?? "—")}
                          </p>
                        </div>
                        <div>
                          <p className="text-[10px] text-[#B0B3BC]">Symbols</p>
                          <p className="mt-0.5 font-mono font-medium text-[#F5F4EF]">
                            {String(selectedNode.node_metadata?.symbol_count ?? 0)}
                          </p>
                        </div>
                        <div>
                          <p className="text-[10px] text-[#B0B3BC]">LOC</p>
                          <p className="mt-0.5 font-mono font-medium text-[#F5F4EF]">
                            {String(selectedNode.node_metadata?.loc ?? 0)}
                          </p>
                        </div>
                      </div>

                      <div className="flex flex-wrap gap-2">
                        <CodeEvidenceLink
                          repositoryId={repoId}
                          runId={runId}
                          filePath={selectedNode.qualified_name}
                          fromPath={currentPath}
                          label="Open in explorer"
                        />
                        <Link
                          href={`/analysis/${runId}/copilot?prompt=${encodeURIComponent(
                            `Explain the role and dependencies of ${selectedNode.qualified_name}`
                          )}`}
                          className={buttonClasses({ variant: "outline", size: "sm" })}
                        >
                          <Bot className="h-3 w-3 text-[#EFC575]" aria-hidden="true" />
                          Ask Copilot
                        </Link>
                      </div>

                      <div>
                        <p className="mb-1.5 font-medium text-[#F5F4EF]">
                          Outgoing ({outgoingEdges.length})
                        </p>
                        {outgoingEdges.length === 0 ? (
                          <p className="text-[#686B73]">None</p>
                        ) : (
                          <ul className="space-y-1.5">
                            {outgoingEdges.map((edge) => (
                              <li key={edge.id} className="flex flex-wrap items-center justify-between gap-1">
                                <span className="truncate font-mono text-[11px] text-[#B0B3BC]">
                                  → {nodeLookup.get(edge.target_node_id)?.name ?? "target"}
                                </span>
                                <CodeEvidenceLink
                                  repositoryId={repoId}
                                  runId={runId}
                                  filePath={edge.evidence_file}
                                  startLine={edge.evidence_line}
                                  fromPath={currentPath}
                                  label={`L${edge.evidence_line}`}
                                />
                              </li>
                            ))}
                          </ul>
                        )}
                      </div>

                      <div>
                        <p className="mb-1.5 font-medium text-[#F5F4EF]">
                          Incoming ({incomingEdges.length})
                        </p>
                        {incomingEdges.length === 0 ? (
                          <p className="text-[#686B73]">None</p>
                        ) : (
                          <ul className="space-y-1.5">
                            {incomingEdges.map((edge) => (
                              <li key={edge.id} className="flex flex-wrap items-center justify-between gap-1">
                                <CodeEvidenceLink
                                  repositoryId={repoId}
                                  runId={runId}
                                  filePath={edge.evidence_file}
                                  startLine={edge.evidence_line}
                                  fromPath={currentPath}
                                  label={`${edge.evidence_file}:${edge.evidence_line}`}
                                />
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
          )}
        </div>
      )}
    </AppShell>
  );
}
