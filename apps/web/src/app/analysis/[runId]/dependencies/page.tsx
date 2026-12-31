"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Search } from "lucide-react";
import type { ArchitectureNode } from "@codemind/shared";
import {
  Badge,
  buttonClasses,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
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
import { CodeEvidenceLink } from "@/components/code-evidence-link";
import { DependencyFlowCanvas } from "@/components/dependency-flow";
import { ApiClientError, apiClient } from "@/lib/api";

type DepTab = "map" | "packages" | "edges" | "cycles";

export default function RunDependenciesPage(): React.ReactElement {
  const params = useParams<{ runId: string }>();
  const runId = params.runId;
  const [tab, setTab] = React.useState<DepTab>("map");
  const [search, setSearch] = React.useState("");
  const [selectedNode, setSelectedNode] = React.useState<ArchitectureNode | null>(null);

  const runQuery = useQuery({
    queryKey: ["analysis-run", runId],
    queryFn: () => apiClient.getAnalysisRun(runId),
    retry: false,
  });

  const depsQuery = useQuery({
    queryKey: ["run-dependencies", runId],
    queryFn: () => apiClient.getRunDependencies(runId),
    retry: false,
  });

  if (depsQuery.error) {
    const err = depsQuery.error;
    return (
      <AppShell title="Dependencies">
        <div className="space-y-4">
          <StatusNotice
            tone="error"
            title={err instanceof ApiClientError && err.status === 403 ? "Access Denied" : "Error"}
            message={err instanceof Error ? err.message : "Unable to load dependency analysis."}
          />
          <Link href="/dependencies" className={buttonClasses({ variant: "outline", size: "sm" })}>
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to Dependencies
          </Link>
        </div>
      </AppShell>
    );
  }

  const data = depsQuery.data;
  const run = runQuery.data;
  const repoId = run?.repository_id;
  const currentPath = `/analysis/${runId}/dependencies`;
  const nodeById = new Map((data?.nodes ?? []).map((n) => [n.id, n]));
  const q = search.trim().toLowerCase();

  const filteredDeps = (data?.declared_dependencies ?? []).filter((d) =>
    q ? `${d.name} ${d.ecosystem} ${d.manifest_path}`.toLowerCase().includes(q) : true
  );
  const filteredEdges = (data?.edges ?? []).filter((e) => {
    if (!q) return true;
    const src = nodeById.get(e.source_node_id)?.qualified_name ?? e.evidence_file;
    const tgt = nodeById.get(e.target_node_id)?.qualified_name ?? "";
    return `${src} ${tgt}`.toLowerCase().includes(q);
  });

  return (
    <AppShell
      title="Dependencies"
      subtitle={`Run ${runId.slice(0, 8)} · Internal import graph, cycles, and declared manifest packages`}
      breadcrumbs={[
        { label: "Dependencies", href: "/dependencies" },
        { label: `Run ${runId.slice(0, 8)}` },
      ]}
      actions={
        <div className="flex flex-wrap items-center gap-2">
          <Link href={`/analysis/${runId}/quality`} className={buttonClasses({ variant: "secondary", size: "sm" })}>
            Code Quality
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
      {depsQuery.isLoading || !data ? (
        <Skeleton className="h-96 w-full" />
      ) : (
        <div className="space-y-5">
          <div className="grid gap-3 sm:grid-cols-4 tabular-nums">
            <Card>
              <CardHeader className="p-4">
                <CardDescription className="text-xs">Declared Packages</CardDescription>
                <CardTitle className="text-2xl">{data.declared_dependencies.length}</CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader className="p-4">
                <CardDescription className="text-xs">Internal AST Edges</CardDescription>
                <CardTitle className="text-2xl">{data.edges.length}</CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader className="p-4">
                <CardDescription className="text-xs">Circular Cycles</CardDescription>
                <CardTitle className="text-2xl">{data.circular_dependencies.length}</CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader className="p-4">
                <CardDescription className="text-xs">Max Depth</CardDescription>
                <CardTitle className="text-2xl">{data.max_dependency_depth}</CardTitle>
              </CardHeader>
            </Card>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="inline-flex rounded-[7px] border border-[#2C2D30] bg-[#070708] p-0.5" role="tablist">
              {(
                [
                  ["map", "Graph"],
                  ["packages", `Packages (${data.declared_dependencies.length})`],
                  ["edges", `Internal Edges (${data.edges.length})`],
                  ["cycles", `Cycles (${data.circular_dependencies.length})`],
                ] as Array<[DepTab, string]>
              ).map(([key, label]) => (
                <button
                  key={key}
                  type="button"
                  role="tab"
                  aria-selected={tab === key}
                  onClick={() => setTab(key)}
                  className={`rounded-[5px] px-3 py-1.5 text-xs font-medium transition-colors ${
                    tab === key ? "bg-[#28231A] text-[#EFC575]" : "text-[#B0B3BC] hover:text-[#F5F4EF]"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            <div className="relative w-64">
              <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-[#686B73]" aria-hidden="true" />
              <Input
                className="pl-8 text-xs"
                placeholder="Filter packages or edges..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
          </div>

          {tab === "map" ? (
            <div className="grid gap-5 lg:grid-cols-12">
              <div className="lg:col-span-8">
                <DependencyFlowCanvas
                  nodes={data.nodes}
                  edges={data.edges}
                  cycles={data.circular_dependencies}
                  selectedNodeId={selectedNode?.id ?? null}
                  onSelectNode={setSelectedNode}
                />
              </div>
              <Card className="lg:col-span-4">
                <CardHeader>
                  <CardTitle className="text-sm">Coupling Hotspots</CardTitle>
                  <CardDescription className="text-xs">
                    Measured fan-in/out &amp; heuristic instability (I = out / (in + out)).
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-2 text-xs">
                  {data.coupling_hotspots.length === 0 ? (
                    <p className="text-[#686B73]">No module nodes extracted.</p>
                  ) : (
                    <div className="max-h-[340px] divide-y divide-[#2C2D30] overflow-y-auto rounded-[8px] border border-[#2C2D30]">
                      {data.coupling_hotspots.map((item) => (
                        <div key={item.file_path} className="space-y-1 p-2.5">
                          <CodeEvidenceLink
                            repositoryId={repoId}
                            runId={runId}
                            filePath={item.file_path}
                            fromPath={currentPath}
                          />
                          <div className="flex flex-wrap gap-1.5 tabular-nums">
                            <Badge tone="neutral">In {item.fan_in}</Badge>
                            <Badge tone="neutral">Out {item.fan_out}</Badge>
                            <Badge tone={item.instability >= 0.8 ? "warning" : "gold"}>
                              I={item.instability}
                            </Badge>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>
          ) : tab === "packages" ? (
            <Table>
              <TableHead>
                <TableRow>
                  <TableHeaderCell>Package</TableHeaderCell>
                  <TableHeaderCell>Version Spec</TableHeaderCell>
                  <TableHeaderCell>Ecosystem</TableHeaderCell>
                  <TableHeaderCell>Manifest</TableHeaderCell>
                  <TableHeaderCell>Flags</TableHeaderCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {filteredDeps.map((dep) => (
                  <TableRow key={dep.id}>
                    <TableCell className="font-mono font-medium">{dep.name}</TableCell>
                    <TableCell className="font-mono text-[#B0B3BC]">{dep.version_spec}</TableCell>
                    <TableCell><Badge tone="neutral">{dep.ecosystem}</Badge></TableCell>
                    <TableCell>
                      <CodeEvidenceLink
                        repositoryId={repoId}
                        runId={runId}
                        filePath={dep.manifest_path}
                        fromPath={currentPath}
                      />
                    </TableCell>
                    <TableCell>
                      <div className="flex flex-wrap gap-1.5">
                        <Badge tone="info">{dep.dependency_type}</Badge>
                        {dep.is_unused_candidate ? (
                          <Badge tone="warning">Unused Candidate (Heuristic)</Badge>
                        ) : null}
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          ) : tab === "edges" ? (
            <Table>
              <TableHead>
                <TableRow>
                  <TableHeaderCell>From Module</TableHeaderCell>
                  <TableHeaderCell>To Module</TableHeaderCell>
                  <TableHeaderCell>Evidence</TableHeaderCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {filteredEdges.map((edge) => (
                  <TableRow key={edge.id}>
                    <TableCell className="font-mono">
                      {nodeById.get(edge.source_node_id)?.qualified_name ?? edge.evidence_file}
                    </TableCell>
                    <TableCell className="font-mono">
                      {nodeById.get(edge.target_node_id)?.qualified_name ?? "unknown"}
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
          ) : data.circular_dependencies.length === 0 ? (
            <StatusNotice
              tone="success"
              title="No circular internal dependencies detected"
              message="NetworkX simple cycle analysis found zero internal module import cycles in parsed JS/TS/Python files."
            />
          ) : (
            <Card>
              <CardHeader>
                <CardTitle className="text-sm text-[#FFAE6B]">
                  Circular Dependencies ({data.circular_dependencies.length})
                </CardTitle>
                <CardDescription className="text-xs">
                  Each cycle is detected via NetworkX on measured internal import edges.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-2 font-mono text-xs text-[#FFAE6B]">
                {data.circular_dependencies.map((cycle, idx) => (
                  <div
                    key={idx}
                    className="rounded-[7px] border border-[#FFAE6B]/30 bg-[#1B1611] px-3 py-2"
                  >
                    {cycle.join(" → ")} → {cycle[0]}
                  </div>
                ))}
              </CardContent>
            </Card>
          )}
        </div>
      )}
    </AppShell>
  );
}
