"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  ArrowLeft,
  CheckCircle2,
  Download,
  FlaskConical,
  GitFork,
  Milestone,
  Wrench,
} from "lucide-react";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
  Input,
  StatusNotice,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { ApiClientError, apiClient } from "@/lib/api";

type TabKey = "refactoring" | "testing" | "impact" | "roadmap";

export default function RunRecommendationsPage(): React.ReactElement {
  const params = useParams<{ runId: string }>();
  const runId = params.runId;

  const [activeTab, setActiveTab] = React.useState<TabKey>("refactoring");
  const [categoryFilter, setCategoryFilter] = React.useState("");
  const [targetFile, setTargetFile] = React.useState("");
  const [targetSymbol, setTargetSymbol] = React.useState("");
  const [copiedId, setCopiedId] = React.useState<string | null>(null);
  const [impactError, setImpactError] = React.useState<string | null>(null);

  const runQuery = useQuery({
    queryKey: ["analysis-run", runId],
    queryFn: () => apiClient.getAnalysisRun(runId),
  });

  const repoId = runQuery.data?.repository_id;
  const projectId = runQuery.data?.project_id;

  const treeQuery = useQuery({
    queryKey: ["repo-tree", repoId],
    queryFn: () => apiClient.getRepositoryTree(repoId!),
    enabled: Boolean(repoId),
  });

  const sourceFiles = React.useMemo(
    () => (treeQuery.data ?? []).filter((f) => !f.is_binary && !f.is_ignored),
    [treeQuery.data]
  );

  React.useEffect(() => {
    if (!targetFile && sourceFiles.length > 0) {
      setTargetFile(sourceFiles[0]!.path);
    }
  }, [sourceFiles, targetFile]);

  const refQuery = useQuery({
    queryKey: ["recommendations-refactoring", runId, categoryFilter],
    queryFn: () => apiClient.getRunRefactoringRecommendations(runId, categoryFilter || undefined),
  });

  const testQuery = useQuery({
    queryKey: ["recommendations-testing", runId],
    queryFn: () => apiClient.getRunTestingRecommendations(runId),
  });

  const roadmapQuery = useQuery({
    queryKey: ["recommendations-roadmap", runId],
    queryFn: () => apiClient.getRunModernizationRoadmap(runId),
  });

  const impactMutation = useMutation({
    mutationFn: () =>
      apiClient.analyzeChangeImpact(runId, {
        target_file: targetFile.trim(),
        target_symbol: targetSymbol.trim() || undefined,
      }),
    onSuccess: () => {
      setImpactError(null);
    },
    onError: (err) => {
      setImpactError(
        err instanceof ApiClientError ? err.message : "Could not compute change impact."
      );
    },
  });

  const downloadRoadmapMarkdown = (): void => {
    if (!roadmapQuery.data) return;
    const blob = new Blob([roadmapQuery.data.markdown], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `modernization-roadmap-${runId.slice(0, 8)}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const impact = impactMutation.data;

  return (
    <AppShell
      title="Engineering Recommendations & Change Impact"
      subtitle="Evidence-backed refactoring guidance, testing gaps with scaffolds, blast-radius simulator, and modernization waves"
      actions={
        projectId ? (
          <Link href={`/projects/${projectId}`}>
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to Project
            </Button>
          </Link>
        ) : undefined
      }
    >
      <div className="space-y-6">
        <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
          <Button
            variant={activeTab === "refactoring" ? "primary" : "outline"}
            size="sm"
            onClick={() => setActiveTab("refactoring")}
          >
            <Wrench className="h-3.5 w-3.5" />
            Refactoring ({refQuery.data?.total ?? 0})
          </Button>
          <Button
            variant={activeTab === "testing" ? "primary" : "outline"}
            size="sm"
            onClick={() => setActiveTab("testing")}
          >
            <FlaskConical className="h-3.5 w-3.5" />
            Testing Gaps ({testQuery.data?.total ?? 0})
          </Button>
          <Button
            variant={activeTab === "impact" ? "primary" : "outline"}
            size="sm"
            onClick={() => setActiveTab("impact")}
          >
            <GitFork className="h-3.5 w-3.5" />
            Change-Impact Simulator
          </Button>
          <Button
            variant={activeTab === "roadmap" ? "primary" : "outline"}
            size="sm"
            onClick={() => setActiveTab("roadmap")}
          >
            <Milestone className="h-3.5 w-3.5" />
            Modernization Roadmap
          </Button>
        </div>

        {activeTab === "refactoring" ? (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant={categoryFilter === "" ? "secondary" : "outline"}
                size="sm"
                onClick={() => setCategoryFilter("")}
              >
                All Categories
              </Button>
              {Object.entries(refQuery.data?.category_counts ?? {}).map(([cat, count]) => (
                <Button
                  key={cat}
                  variant={categoryFilter === cat ? "secondary" : "outline"}
                  size="sm"
                  onClick={() => setCategoryFilter(cat)}
                >
                  {cat} ({count})
                </Button>
              ))}
            </div>

            {(refQuery.data?.items.length ?? 0) === 0 ? (
              <EmptyState
                icon={<CheckCircle2 className="h-5 w-5" />}
                title="No refactoring alerts in this filter"
                description="All analyzed functions and module relationships fall cleanly within complexity/coupling thresholds."
              />
            ) : (
              <div className="space-y-4">
                {refQuery.data?.items.map((item) => (
                  <Card key={item.id}>
                    <CardHeader className="flex flex-row items-start justify-between gap-4">
                      <div>
                        <CardTitle className="text-base">{item.title}</CardTitle>
                        <CardDescription className="mt-1 font-mono text-xs">
                          {item.file_path}:{item.start_line}-{item.end_line}
                        </CardDescription>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge tone="blue">{item.category}</Badge>
                        <Badge tone={item.priority_score >= 80 ? "red" : "amber"}>
                          Priority {item.priority_score}
                        </Badge>
                      </div>
                    </CardHeader>
                    <CardContent className="space-y-3 text-sm">
                      <div className="rounded border border-slate-800 bg-slate-950/60 p-3 text-xs text-slate-300">
                        <span className="font-semibold text-slate-200">Evidence: </span>
                        {item.evidence}
                      </div>
                      <p className="text-slate-200">{item.problem_statement}</p>
                      <div className="grid gap-3 md:grid-cols-2 text-xs">
                        <div className="rounded border border-slate-800/80 bg-slate-900/50 p-3">
                          <p className="font-semibold text-emerald-300">Proposed Change</p>
                          <p className="mt-1 text-slate-300">{item.proposed_change}</p>
                        </div>
                        <div className="rounded border border-slate-800/80 bg-slate-900/50 p-3">
                          <p className="font-semibold text-blue-300">Expected Benefit & Risks</p>
                          <p className="mt-1 text-slate-300">{item.expected_benefit}</p>
                          <p className="mt-1 text-slate-400">Risk: {item.risks}</p>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </div>
        ) : null}

        {activeTab === "testing" ? (
          (testQuery.data?.items.length ?? 0) === 0 ? (
            <EmptyState
              icon={<FlaskConical className="h-5 w-5" />}
              title="No major untested paths flagged"
              description="High-complexity functions and discovered API handlers already have matching test references."
            />
          ) : (
            <div className="space-y-4">
              {testQuery.data?.items.map((gap) => (
                <Card key={gap.id}>
                  <CardHeader className="flex flex-row items-start justify-between gap-4">
                    <div>
                      <CardTitle className="text-base">
                        {gap.target_symbol ? `${gap.target_symbol}()` : gap.target_file}
                      </CardTitle>
                      <CardDescription className="mt-1 font-mono text-xs">
                        {gap.target_file}
                      </CardDescription>
                    </div>
                    <Badge tone={gap.priority_score >= 80 ? "red" : "amber"}>
                      Priority {gap.priority_score}
                    </Badge>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    <p className="text-sm text-slate-200">{gap.reason}</p>
                    <div>
                      <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                        Recommended Test Scenarios
                      </p>
                      <ul className="mt-1 list-disc space-y-1 pl-5 text-xs text-slate-300">
                        {gap.suggested_cases.map((c, idx) => (
                          <li key={idx}>{c}</li>
                        ))}
                      </ul>
                    </div>
                    {gap.scaffold_code ? (
                      <div>
                        <div className="mb-1 flex items-center justify-between">
                          <span className="text-xs font-semibold text-slate-400">
                            Starter Test Scaffold
                          </span>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => {
                              void navigator.clipboard?.writeText(gap.scaffold_code);
                              setCopiedId(gap.id);
                              setTimeout(() => setCopiedId(null), 1500);
                            }}
                          >
                            {copiedId === gap.id ? "Copied" : "Copy Scaffold"}
                          </Button>
                        </div>
                        <pre className="max-h-48 overflow-auto rounded-md border border-slate-800 bg-slate-950 p-3 font-mono text-xs text-emerald-200">
                          {gap.scaffold_code}
                        </pre>
                      </div>
                    ) : null}
                  </CardContent>
                </Card>
              ))}
            </div>
          )
        ) : null}

        {activeTab === "impact" ? (
          <div className="space-y-6">
            {impactError ? <StatusNotice tone="error" message={impactError} /> : null}
            <Card>
              <CardHeader>
                <CardTitle>Change-Impact Blast Radius Simulator</CardTitle>
                <CardDescription>
                  Select any indexed module to traverse reverse import dependencies, impacted API
                  endpoints, and security findings.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    if (!targetFile.trim()) return;
                    impactMutation.mutate();
                  }}
                  className="grid gap-3 md:grid-cols-3"
                >
                  <div className="space-y-1">
                    <label className="text-xs text-slate-400">Target Repository File</label>
                    <select
                      value={targetFile}
                      onChange={(e) => setTargetFile(e.target.value)}
                      className="w-full rounded-md border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-slate-100"
                    >
                      {sourceFiles.map((f) => (
                        <option key={f.id} value={f.path}>
                          {f.path}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-1">
                    <label className="text-xs text-slate-400">Optional Target Symbol</label>
                    <Input
                      placeholder="e.g. calculate_invoice_total"
                      value={targetSymbol}
                      onChange={(e) => setTargetSymbol(e.target.value)}
                    />
                  </div>
                  <div className="flex items-end">
                    <Button
                      type="submit"
                      className="w-full"
                      disabled={!targetFile || impactMutation.isPending}
                    >
                      {impactMutation.isPending ? "Analyzing..." : "Simulate Change Impact"}
                    </Button>
                  </div>
                </form>
              </CardContent>
            </Card>

            {impact ? (
              <div className="space-y-4">
                <Card>
                  <CardContent className="flex flex-wrap items-center justify-between gap-4 py-4">
                    <div>
                      <p className="text-sm font-medium text-slate-100">{impact.summary}</p>
                      <p className="mt-1 text-xs text-slate-400">Basis: {impact.analysis_basis}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge
                        tone={
                          impact.risk_level === "CRITICAL" || impact.risk_level === "HIGH"
                            ? "red"
                            : impact.risk_level === "MEDIUM"
                              ? "amber"
                              : "green"
                        }
                      >
                        {impact.risk_level} RISK ({impact.impact_score}/100)
                      </Badge>
                    </div>
                  </CardContent>
                </Card>

                <div className="grid gap-4 md:grid-cols-2">
                  <Card>
                    <CardHeader>
                      <CardTitle className="text-sm">
                        Direct Dependents ({impact.direct_dependents.length})
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-1 text-xs font-mono text-slate-300">
                      {impact.direct_dependents.length === 0 ? (
                        <span className="text-slate-500">None detected.</span>
                      ) : (
                        impact.direct_dependents.map((f) => <div key={f}>{f}</div>)
                      )}
                    </CardContent>
                  </Card>

                  <Card>
                    <CardHeader>
                      <CardTitle className="text-sm">
                        Transitive Blast Radius ({impact.transitive_dependents.length})
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-1 text-xs font-mono text-slate-300">
                      {impact.transitive_dependents.length === 0 ? (
                        <span className="text-slate-500">No transitive dependents detected.</span>
                      ) : (
                        impact.transitive_dependents.map((f) => <div key={f}>{f}</div>)
                      )}
                    </CardContent>
                  </Card>

                  <Card>
                    <CardHeader>
                      <CardTitle className="text-sm">
                        Impacted API Endpoints ({impact.impacted_endpoints.length})
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-1 text-xs font-mono text-blue-300">
                      {impact.impacted_endpoints.length === 0 ? (
                        <span className="text-slate-500">No endpoints affected.</span>
                      ) : (
                        impact.impacted_endpoints.map((ep, idx) => (
                          <div key={idx}>
                            {String(ep.http_method)} {String(ep.route_path)} ({String(ep.file_path)})
                          </div>
                        ))
                      )}
                    </CardContent>
                  </Card>

                  <Card>
                    <CardHeader>
                      <CardTitle className="text-sm">
                        Recommended Regression Test Targets ({impact.recommended_test_targets.length})
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-1 text-xs font-mono text-emerald-300">
                      {impact.recommended_test_targets.length === 0 ? (
                        <span className="text-slate-500">
                          No existing test files match — consult Testing Gaps tab to scaffold tests.
                        </span>
                      ) : (
                        impact.recommended_test_targets.map((t) => <div key={t}>{t}</div>)
                      )}
                    </CardContent>
                  </Card>
                </div>
              </div>
            ) : null}
          </div>
        ) : null}

        {activeTab === "roadmap" && roadmapQuery.data ? (
          <div className="space-y-4">
            <Card>
              <CardContent className="flex flex-wrap items-center justify-between gap-4 py-4">
                <div>
                  <p className="text-sm font-medium text-slate-100">{roadmapQuery.data.summary}</p>
                  <p className="mt-1 text-xs text-slate-400">
                    All effort figures are heuristic planning estimates (is_estimate = true), not
                    measured telemetry.
                  </p>
                </div>
                <Button variant="secondary" size="sm" onClick={downloadRoadmapMarkdown}>
                  <Download className="h-3.5 w-3.5" />
                  Export Roadmap (.md)
                </Button>
              </CardContent>
            </Card>

            {roadmapQuery.data.waves.map((wave) => (
              <Card key={wave.wave_number}>
                <CardHeader className="flex flex-row items-start justify-between gap-4">
                  <div>
                    <CardTitle className="text-base">{wave.name}</CardTitle>
                    <CardDescription className="mt-1">{wave.objective}</CardDescription>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge
                      tone={
                        wave.priority === "CRITICAL"
                          ? "red"
                          : wave.priority === "HIGH"
                            ? "amber"
                            : "blue"
                      }
                    >
                      {wave.priority}
                    </Badge>
                    <Badge tone="neutral">
                      Est. {wave.estimated_min_hrs}-{wave.estimated_max_hrs}h
                    </Badge>
                  </div>
                </CardHeader>
                <CardContent className="space-y-2">
                  {wave.items.length === 0 ? (
                    <p className="text-xs text-slate-500">No items assigned to this wave.</p>
                  ) : (
                    wave.items.map((step, idx) => (
                      <div
                        key={idx}
                        className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-800 bg-slate-950/60 p-3 text-xs"
                      >
                        <div>
                          <div className="flex items-center gap-2">
                            <Badge tone="neutral">{step.item_type}</Badge>
                            <span className="font-medium text-slate-100">{step.title}</span>
                          </div>
                          <p className="mt-1 text-slate-400">{step.rationale}</p>
                        </div>
                        <span className="font-mono text-slate-400">
                          Est. {step.estimated_min_hrs}-{step.estimated_max_hrs}h
                        </span>
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        ) : null}
      </div>
    </AppShell>
  );
}
