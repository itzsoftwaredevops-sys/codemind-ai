"use client";

import * as React from "react";
import Link from "next/link";
import { Suspense } from "react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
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
  buttonClasses,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
  Input,
  Select,
  StatusNotice,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { CodeEvidenceLink } from "@/components/code-evidence-link";
import { ApiClientError, apiClient } from "@/lib/api";

type TabKey = "refactoring" | "testing" | "impact" | "roadmap";
const VALID_TABS = new Set<TabKey>(["refactoring", "testing", "impact", "roadmap"]);

function RecommendationsInner(): React.ReactElement {
  const params = useParams<{ runId: string }>();
  const searchParams = useSearchParams();
  const router = useRouter();
  const runId = params.runId;

  const initialTab = searchParams.get("tab") as TabKey | null;
  const [activeTab, setActiveTab] = React.useState<TabKey>(
    initialTab && VALID_TABS.has(initialTab) ? initialTab : "refactoring"
  );
  const [categoryFilter, setCategoryFilter] = React.useState("");
  const [targetFile, setTargetFile] = React.useState("");
  const [targetSymbol, setTargetSymbol] = React.useState("");
  const [copiedId, setCopiedId] = React.useState<string | null>(null);
  const [impactError, setImpactError] = React.useState<string | null>(null);

  const selectTab = (next: TabKey): void => {
    setActiveTab(next);
    router.replace(`/analysis/${runId}/recommendations?tab=${next}`, { scroll: false });
  };

  const runQuery = useQuery({
    queryKey: ["analysis-run", runId],
    queryFn: () => apiClient.getAnalysisRun(runId),
  });

  const repoId = runQuery.data?.repository_id;
  const projectId = runQuery.data?.project_id;
  const currentPath = `/analysis/${runId}/recommendations?tab=${activeTab}`;

  const treeQuery = useQuery({
    queryKey: ["repo-tree", repoId, runId],
    queryFn: () => apiClient.getRepositoryTree(repoId!, { run_id: runId }),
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
    onSuccess: () => setImpactError(null),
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
      title="Modernization & Change Impact"
      subtitle={`Run ${runId.slice(0, 8)} · Evidence-backed refactoring, read-only test scaffolds, impact simulator & roadmap`}
      breadcrumbs={[
        { label: "Modernization", href: "/recommendations" },
        { label: `Run ${runId.slice(0, 8)}` },
      ]}
      actions={
        projectId ? (
          <Link
            href={`/projects/${projectId}`}
            className={buttonClasses({ variant: "outline", size: "sm" })}
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Back to Project
          </Link>
        ) : undefined
      }
    >
      <div className="space-y-5">
        <div className="flex flex-wrap gap-2 border-b border-[#2C2D30] pb-3" role="tablist">
          {(
            [
              ["refactoring", `Refactoring (${refQuery.data?.total ?? 0})`, Wrench],
              ["testing", `Testing Gaps (${testQuery.data?.total ?? 0})`, FlaskConical],
              ["impact", "Change-Impact Simulator", GitFork],
              ["roadmap", "Modernization Roadmap", Milestone],
            ] as Array<[TabKey, string, React.ComponentType<{ className?: string }>]>
          ).map(([key, label, Icon]) => (
            <Button
              key={key}
              role="tab"
              aria-selected={activeTab === key}
              variant={activeTab === key ? "primary" : "outline"}
              size="sm"
              onClick={() => selectTab(key)}
            >
              <Icon className="h-3.5 w-3.5" aria-hidden="true" />
              {label}
            </Button>
          ))}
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
                description="All analyzed functions and module relationships fall within complexity and coupling thresholds."
              />
            ) : (
              <div className="space-y-4">
                {refQuery.data?.items.map((item) => (
                  <Card key={item.id}>
                    <CardHeader className="flex flex-row flex-wrap items-start justify-between gap-4">
                      <div className="space-y-1.5">
                        <CardTitle className="text-base">{item.title}</CardTitle>
                        <CodeEvidenceLink
                          repositoryId={repoId}
                          runId={runId}
                          filePath={item.file_path}
                          startLine={item.start_line}
                          endLine={item.end_line}
                          fromPath={currentPath}
                        />
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge tone="info">{item.category}</Badge>
                        <Badge tone={item.priority_score >= 80 ? "error" : "warning"}>
                          Priority {item.priority_score}
                        </Badge>
                      </div>
                    </CardHeader>
                    <CardContent className="space-y-3 text-xs">
                      <div className="rounded-[7px] border border-[#2C2D30] bg-[#0C0D0F] p-3 text-[#B0B3BC]">
                        <span className="font-semibold text-[#F5F4EF]">Evidence: </span>
                        {item.evidence}
                      </div>
                      <p className="text-sm text-[#F5F4EF]">{item.problem_statement}</p>
                      <div className="grid gap-3 md:grid-cols-2">
                        <div className="rounded-[7px] border border-[#2C2D30] bg-[#0C0D0F] p-3">
                          <p className="font-semibold text-[#89D8B4]">Proposed Change (Read-Only)</p>
                          <p className="mt-1 text-[#B0B3BC]">{item.proposed_change}</p>
                        </div>
                        <div className="rounded-[7px] border border-[#2C2D30] bg-[#0C0D0F] p-3">
                          <p className="font-semibold text-[#A9CAEF]">Benefit &amp; Risks</p>
                          <p className="mt-1 text-[#B0B3BC]">{item.expected_benefit}</p>
                          <p className="mt-1 text-[#FFAE6B]">Risk: {item.risks}</p>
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
              <StatusNotice
                tone="info"
                title="Static test discovery vs. runtime coverage"
                message="Test gap alerts reflect static symbol references inside test files — not runtime line coverage. Scaffolds are read-only and never executed on submitted code."
              />
              {testQuery.data?.items.map((gap) => (
                <Card key={gap.id}>
                  <CardHeader className="flex flex-row flex-wrap items-start justify-between gap-4">
                    <div className="space-y-1.5">
                      <CardTitle className="text-base">
                        {gap.target_symbol ? `${gap.target_symbol}()` : gap.target_file}
                      </CardTitle>
                      <CodeEvidenceLink
                        repositoryId={repoId}
                        runId={runId}
                        filePath={gap.target_file}
                        fromPath={currentPath}
                      />
                    </div>
                    <Badge tone={gap.priority_score >= 80 ? "error" : "warning"}>
                      Priority {gap.priority_score}
                    </Badge>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    <p className="text-sm text-[#F5F4EF]">{gap.reason}</p>
                    <div>
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-[#B0B3BC]">
                        Recommended Test Scenarios
                      </p>
                      <ul className="mt-1 list-disc space-y-1 pl-5 text-xs text-[#B0B3BC]">
                        {gap.suggested_cases.map((c, idx) => (
                          <li key={idx}>{c}</li>
                        ))}
                      </ul>
                    </div>
                    {gap.scaffold_code ? (
                      <div>
                        <div className="mb-1.5 flex items-center justify-between">
                          <span className="text-xs font-semibold text-[#B0B3BC]">
                            Starter Test Scaffold (Read-Only)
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
                        <pre className="max-h-48 overflow-auto rounded-[7px] border border-[#2C2D30] bg-[#070708] p-3 font-mono text-xs text-[#89D8B4]">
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
          <div className="space-y-5">
            {impactError ? <StatusNotice tone="error" message={impactError} /> : null}
            <Card>
              <CardHeader>
                <CardTitle>Change-Impact Blast Radius Simulator</CardTitle>
                <CardDescription>
                  Select an indexed module to traverse reverse dependencies, impacted API routes,
                  and related regression test targets (static/heuristic estimate).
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
                    <label htmlFor="impact-file" className="text-xs text-[#B0B3BC]">
                      Target Repository File
                    </label>
                    <Select
                      id="impact-file"
                      value={targetFile}
                      onChange={(e) => setTargetFile(e.target.value)}
                      className="w-full text-xs"
                    >
                      {sourceFiles.map((f) => (
                        <option key={f.id} value={f.path}>
                          {f.path}
                        </option>
                      ))}
                    </Select>
                  </div>
                  <div className="space-y-1">
                    <label htmlFor="impact-symbol" className="text-xs text-[#B0B3BC]">
                      Optional Target Symbol
                    </label>
                    <Input
                      id="impact-symbol"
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
                      <p className="text-sm font-medium text-[#F5F4EF]">{impact.summary}</p>
                      <p className="mt-1 text-xs text-[#B0B3BC]">Basis: {impact.analysis_basis}</p>
                    </div>
                    <Badge
                      tone={
                        impact.risk_level === "CRITICAL" || impact.risk_level === "HIGH"
                          ? "error"
                          : impact.risk_level === "MEDIUM"
                            ? "warning"
                            : "success"
                      }
                    >
                      {impact.risk_level} RISK ({impact.impact_score}/100)
                    </Badge>
                  </CardContent>
                </Card>

                <div className="grid gap-4 md:grid-cols-2">
                  <Card>
                    <CardHeader>
                      <CardTitle className="text-sm">
                        Direct Dependents ({impact.direct_dependents.length})
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="flex flex-wrap gap-1.5">
                      {impact.direct_dependents.length === 0 ? (
                        <span className="text-xs text-[#686B73]">None detected.</span>
                      ) : (
                        impact.direct_dependents.map((f) => (
                          <CodeEvidenceLink
                            key={f}
                            repositoryId={repoId}
                            runId={runId}
                            filePath={f}
                            fromPath={currentPath}
                          />
                        ))
                      )}
                    </CardContent>
                  </Card>

                  <Card>
                    <CardHeader>
                      <CardTitle className="text-sm">
                        Transitive Blast Radius ({impact.transitive_dependents.length})
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="flex flex-wrap gap-1.5">
                      {impact.transitive_dependents.length === 0 ? (
                        <span className="text-xs text-[#686B73]">No transitive dependents detected.</span>
                      ) : (
                        impact.transitive_dependents.map((f) => (
                          <CodeEvidenceLink
                            key={f}
                            repositoryId={repoId}
                            runId={runId}
                            filePath={f}
                            fromPath={currentPath}
                          />
                        ))
                      )}
                    </CardContent>
                  </Card>

                  <Card>
                    <CardHeader>
                      <CardTitle className="text-sm">
                        Impacted API Endpoints ({impact.impacted_endpoints.length})
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-1 font-mono text-xs text-[#A9CAEF]">
                      {impact.impacted_endpoints.length === 0 ? (
                        <span className="text-[#686B73]">No endpoints affected.</span>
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
                        Regression Test Targets ({impact.recommended_test_targets.length})
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-1 font-mono text-xs text-[#89D8B4]">
                      {impact.recommended_test_targets.length === 0 ? (
                        <span className="text-[#686B73]">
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
                  <p className="text-sm font-medium text-[#F5F4EF]">{roadmapQuery.data.summary}</p>
                  <p className="mt-1 text-xs text-[#B0B3BC]">
                    All effort figures are heuristic planning estimates (is_estimate = true).
                  </p>
                </div>
                <Button variant="secondary" size="sm" onClick={downloadRoadmapMarkdown}>
                  <Download className="h-3.5 w-3.5" aria-hidden="true" />
                  Export Roadmap (.md)
                </Button>
              </CardContent>
            </Card>

            {roadmapQuery.data.waves.map((wave) => (
              <Card key={wave.wave_number}>
                <CardHeader className="flex flex-row flex-wrap items-start justify-between gap-4">
                  <div>
                    <CardTitle className="text-base">{wave.name}</CardTitle>
                    <CardDescription className="mt-1">{wave.objective}</CardDescription>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge
                      tone={
                        wave.priority === "CRITICAL"
                          ? "error"
                          : wave.priority === "HIGH"
                            ? "warning"
                            : "info"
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
                    <p className="text-xs text-[#686B73]">No items assigned to this wave.</p>
                  ) : (
                    wave.items.map((step, idx) => (
                      <div
                        key={idx}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-[7px] border border-[#2C2D30] bg-[#0C0D0F] p-3 text-xs"
                      >
                        <div>
                          <div className="flex items-center gap-2">
                            <Badge tone="neutral">{step.item_type}</Badge>
                            <span className="font-medium text-[#F5F4EF]">{step.title}</span>
                          </div>
                          <p className="mt-1 text-[#B0B3BC]">{step.rationale}</p>
                        </div>
                        <span className="font-mono text-[#B0B3BC] tabular-nums">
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

export default function RunRecommendationsPage(): React.ReactElement {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#0C0D0F]" />}>
      <RecommendationsInner />
    </Suspense>
  );
}
