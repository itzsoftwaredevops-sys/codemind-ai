"use client";

import * as React from "react";
import Link from "next/link";
import { Suspense } from "react";
import { useParams, useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowLeft,
  Check,
  ChevronDown,
  ChevronRight,
  Copy,
  FileCode2,
  Folder,
  FolderOpen,
  Search,
  WrapText,
} from "lucide-react";
import type { RepositoryFile } from "@codemind/shared";
import {
  Badge,
  Button,
  buttonClasses,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Input,
  Select,
  Skeleton,
  StatusNotice,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { ApiClientError, apiClient } from "@/lib/api";

interface TreeNode {
  name: string;
  path: string;
  kind: "dir" | "file";
  file?: RepositoryFile;
  children: TreeNode[];
}

function buildFileTree(files: RepositoryFile[]): TreeNode[] {
  const root: TreeNode = { name: "", path: "", kind: "dir", children: [] };
  const dirMap = new Map<string, TreeNode>([["", root]]);

  for (const file of files) {
    const parts = file.path.split("/").filter(Boolean);
    let currentPath = "";
    let parent = root;
    for (let i = 0; i < parts.length - 1; i++) {
      const seg = parts[i]!;
      currentPath = currentPath ? `${currentPath}/${seg}` : seg;
      let existing = dirMap.get(currentPath);
      if (!existing) {
        existing = { name: seg, path: currentPath, kind: "dir", children: [] };
        dirMap.set(currentPath, existing);
        parent.children.push(existing);
      }
      parent = existing;
    }
    parent.children.push({
      name: parts[parts.length - 1] ?? file.path,
      path: file.path,
      kind: "file",
      file,
      children: [],
    });
  }

  const sortNodes = (nodes: TreeNode[]): TreeNode[] => {
    nodes.sort((a, b) => {
      if (a.kind !== b.kind) return a.kind === "dir" ? -1 : 1;
      return a.name.localeCompare(b.name);
    });
    for (const n of nodes) {
      if (n.kind === "dir") sortNodes(n.children);
    }
    return nodes;
  };
  return sortNodes(root.children);
}

function ExplorerInner(): React.ReactElement {
  const params = useParams<{ repoId: string }>();
  const searchParams = useSearchParams();
  const repoId = params.repoId;

  const urlRunId = searchParams.get("run_id") ?? "";
  const urlPath = searchParams.get("path") ?? "";
  const urlLine = Number(searchParams.get("line") ?? "0") || 0;
  const urlEndLine = Number(searchParams.get("end_line") ?? "0") || urlLine;
  const urlFrom = searchParams.get("from") ?? "";

  const [selectedRunId, setSelectedRunId] = React.useState(urlRunId);
  const [search, setSearch] = React.useState("");
  const [languageFilter, setLanguageFilter] = React.useState("");
  const [selectedFileId, setSelectedFileId] = React.useState<string | null>(null);
  const [collapsedDirs, setCollapsedDirs] = React.useState<Set<string>>(new Set());
  const [wrapLines, setWrapLines] = React.useState(false);
  const [jumpLine, setJumpLine] = React.useState("");
  const [activeHighlight, setActiveHighlight] = React.useState<{ start: number; end: number } | null>(
    urlLine > 0 ? { start: urlLine, end: Math.max(urlLine, urlEndLine) } : null
  );
  const [copied, setCopied] = React.useState(false);
  const lineRefs = React.useRef<Record<number, HTMLDivElement | null>>({});

  const repoQuery = useQuery({
    queryKey: ["repository", repoId],
    queryFn: () => apiClient.getRepository(repoId),
    retry: false,
  });
  const repo = repoQuery.data;

  const runsQuery = useQuery({
    queryKey: ["project-runs", repo?.project_id],
    queryFn: () => apiClient.listProjectAnalysisRuns(repo!.project_id),
    enabled: Boolean(repo?.project_id),
  });

  const repoCompletedRuns = React.useMemo(
    () => (runsQuery.data ?? []).filter((r) => r.repository_id === repoId && r.status === "COMPLETED"),
    [runsQuery.data, repoId]
  );

  React.useEffect(() => {
    if (!selectedRunId && repoCompletedRuns.length > 0) {
      setSelectedRunId(repoCompletedRuns[0]!.id);
    }
  }, [selectedRunId, repoCompletedRuns]);

  const activeRun =
    repoCompletedRuns.find((r) => r.id === selectedRunId) ?? repoCompletedRuns[0] ?? null;

  const treeQuery = useQuery({
    queryKey: ["repo-tree", repoId, activeRun?.id ?? "latest", search, languageFilter],
    queryFn: () =>
      apiClient.getRepositoryTree(repoId, {
        run_id: activeRun?.id || undefined,
        search: search || undefined,
        language: languageFilter || undefined,
      }),
    enabled: Boolean(repo),
  });

  const files = React.useMemo(() => treeQuery.data ?? [], [treeQuery.data]);
  const treeNodes = React.useMemo(() => buildFileTree(files), [files]);

  // Auto-select deep-linked ?path= file
  React.useEffect(() => {
    if (urlPath && files.length > 0) {
      const matched = files.find((f) => f.path === urlPath);
      if (matched && selectedFileId !== matched.id) {
        setSelectedFileId(matched.id);
      }
    }
  }, [urlPath, files, selectedFileId]);

  const fileContentQuery = useQuery({
    queryKey: ["repo-file-content", repoId, selectedFileId],
    queryFn: () => apiClient.getRepositoryFileContent(repoId, selectedFileId!),
    enabled: Boolean(selectedFileId),
    retry: false,
  });

  const contentLines = React.useMemo(() => {
    if (!fileContentQuery.data) return [];
    return fileContentQuery.data.content.split(/\r?\n/);
  }, [fileContentQuery.data]);

  React.useEffect(() => {
    if (activeHighlight && fileContentQuery.data) {
      const el = lineRefs.current[activeHighlight.start];
      if (el) {
        el.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    }
  }, [activeHighlight, fileContentQuery.data]);

  if (repoQuery.error) {
    const err = repoQuery.error;
    return (
      <AppShell title="Repository Explorer">
        <div className="space-y-4">
          <StatusNotice
            tone="error"
            title={err instanceof ApiClientError && err.status === 403 ? "Access Denied" : "Error"}
            message={err instanceof Error ? err.message : "Could not load repository."}
          />
          <Link href="/explorer" className={buttonClasses({ variant: "outline", size: "sm" })}>
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to Explorer
          </Link>
        </div>
      </AppShell>
    );
  }

  const availableLanguages = Array.from(
    new Set((activeRun?.detected_languages ?? []).map((l) => l.language))
  );
  const manifests = Array.isArray(activeRun?.coverage_summary?.manifests)
    ? (activeRun?.coverage_summary?.manifests as string[])
    : [];

  const toggleDir = (dirPath: string): void => {
    setCollapsedDirs((prev) => {
      const next = new Set(prev);
      if (next.has(dirPath)) next.delete(dirPath);
      else next.add(dirPath);
      return next;
    });
  };

  const renderTree = (nodes: TreeNode[], depth = 0): React.ReactNode =>
    nodes.map((node) => {
      if (node.kind === "dir") {
        const isClosed = collapsedDirs.has(node.path) && !search.trim();
        return (
          <div key={`dir-${node.path}`}>
            <button
              type="button"
              onClick={() => toggleDir(node.path)}
              style={{ paddingLeft: `${depth * 12 + 10}px` }}
              className="flex w-full items-center gap-1.5 py-1.5 pr-3 text-left text-xs text-[#B0B3BC] hover:bg-[#1B1D21]/60 hover:text-[#F5F4EF]"
            >
              {isClosed ? (
                <ChevronRight className="h-3.5 w-3.5 shrink-0 text-[#686B73]" aria-hidden="true" />
              ) : (
                <ChevronDown className="h-3.5 w-3.5 shrink-0 text-[#686B73]" aria-hidden="true" />
              )}
              {isClosed ? (
                <Folder className="h-3.5 w-3.5 shrink-0 text-[#EFC575]/80" aria-hidden="true" />
              ) : (
                <FolderOpen className="h-3.5 w-3.5 shrink-0 text-[#EFC575]" aria-hidden="true" />
              )}
              <span className="truncate font-mono">{node.name}</span>
            </button>
            {!isClosed ? renderTree(node.children, depth + 1) : null}
          </div>
        );
      }

      const file = node.file!;
      const active = selectedFileId === file.id;
      return (
        <button
          key={file.id}
          type="button"
          onClick={() => {
            setSelectedFileId(file.id);
            setActiveHighlight(null);
          }}
          style={{ paddingLeft: `${depth * 12 + 24}px` }}
          className={`flex w-full items-center justify-between gap-2 border-l-2 py-1.5 pr-3 text-left text-xs transition-colors ${
            active
              ? "border-[#EFC575] bg-[#28231A] text-[#F5F4EF]"
              : "border-transparent text-[#B0B3BC] hover:bg-[#1B1D21]/60 hover:text-[#F5F4EF]"
          }`}
          aria-label={file.path}
        >
          <span className="flex min-w-0 items-center gap-1.5">
            <FileCode2
              className={`h-3.5 w-3.5 shrink-0 ${active ? "text-[#EFC575]" : "text-[#686B73]"}`}
              aria-hidden="true"
            />
            <span className="truncate font-mono">{node.name}</span>
          </span>
          {file.is_manifest ? <Badge tone="gold">Manifest</Badge> : null}
        </button>
      );
    });

  const handleCopy = async (): Promise<void> => {
    if (!fileContentQuery.data) return;
    await navigator.clipboard.writeText(fileContentQuery.data.content);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1600);
  };

  const handleJump = (e: React.FormEvent): void => {
    e.preventDefault();
    const num = Number(jumpLine);
    if (!Number.isFinite(num) || num < 1 || num > contentLines.length) return;
    setActiveHighlight({ start: Math.floor(num), end: Math.floor(num) });
  };

  return (
    <AppShell
      title={repo?.name ?? "Repository Explorer"}
      subtitle={
        repo
          ? `${repo.source_type} · Branch: ${repo.default_branch}${
              activeRun ? ` · Run ${activeRun.id.slice(0, 8)}` : ""
            }`
          : "Loading repository..."
      }
      breadcrumbs={[
        { label: "Explorer", href: "/explorer" },
        ...(repo ? [{ label: "Project", href: `/projects/${repo.project_id}` }] : []),
        { label: repo?.name ?? "Repository" },
      ]}
      actions={
        <div className="flex flex-wrap items-center gap-2">
          {urlFrom ? (
            <Link href={urlFrom} className={buttonClasses({ variant: "secondary", size: "sm" })}>
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Return to previous view
            </Link>
          ) : null}
          {repo ? (
            <Link
              href={`/projects/${repo.project_id}`}
              className={buttonClasses({ variant: "outline", size: "sm" })}
            >
              Project
            </Link>
          ) : null}
        </div>
      }
    >
      <div className="space-y-4">
        {/* Compact Run Views Sub-Nav (replaces overflowing 10-button header) */}
        {activeRun ? (
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-[10px] border border-[#2C2D30] bg-[#141518] px-3.5 py-2.5">
            <div className="flex flex-wrap items-center gap-1.5 text-xs">
              {[
                ["architecture", "Architecture"],
                ["dependencies", "Dependencies"],
                ["quality", "Quality"],
                ["security", "Security"],
                ["technical-debt", "Tech Debt"],
                ["api", "API Docs"],
                ["database", "Database"],
                ["copilot", "Copilot"],
                ["recommendations", "Modernization"],
                ["reports", "Reports"],
              ].map(([seg, label]) => (
                <Link
                  key={seg}
                  href={`/analysis/${activeRun.id}/${seg}`}
                  className="rounded-[5px] border border-[#2C2D30] bg-[#0C0D0F] px-2.5 py-1 text-[11px] font-medium text-[#B0B3BC] transition-colors hover:border-[#686B73] hover:text-[#F5F4EF]"
                >
                  {label}
                </Link>
              ))}
            </div>
            {repoCompletedRuns.length > 1 ? (
              <Select
                aria-label="Select analysis snapshot"
                value={activeRun.id}
                onChange={(e) => {
                  setSelectedRunId(e.target.value);
                  setSelectedFileId(null);
                }}
                className="h-8 text-xs"
              >
                {repoCompletedRuns.map((r) => (
                  <option key={r.id} value={r.id}>
                    Snapshot {r.id.slice(0, 8)} ({new Date(r.created_at).toLocaleDateString()})
                  </option>
                ))}
              </Select>
            ) : null}
          </div>
        ) : null}

        {activeRun ? (
          <div className="flex flex-wrap items-center gap-2 text-xs">
            {activeRun.detected_languages.map((dl) => (
              <Badge key={dl.id} tone={dl.support_tier === "FULL" ? "success" : "neutral"}>
                {dl.language}: {dl.file_count} files · {dl.line_count} lines ({dl.support_tier})
                {dl.frameworks.length > 0 ? ` · ${dl.frameworks.join(", ")}` : ""}
              </Badge>
            ))}
            {manifests.length > 0 ? (
              <span className="font-mono text-[11px] text-[#B0B3BC]">
                Manifests: {manifests.join(", ")}
              </span>
            ) : null}
          </div>
        ) : null}

        <div className="grid gap-5 lg:grid-cols-12">
          {/* File Tree */}
          <Card className="min-w-0 overflow-hidden lg:col-span-4">
            <CardHeader className="space-y-2.5 border-b border-[#2C2D30] p-3.5">
              <CardTitle className="text-sm tabular-nums">
                Indexed Files ({files.length})
              </CardTitle>
              <div className="flex flex-wrap gap-2">
                <div className="relative min-w-[140px] flex-1">
                  <Search
                    className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-[#686B73]"
                    aria-hidden="true"
                  />
                  <Input
                    className="h-8 pl-8 text-xs"
                    placeholder="Filter path..."
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                  />
                </div>
                <Select
                  aria-label="Filter by language"
                  value={languageFilter}
                  onChange={(e) => setLanguageFilter(e.target.value)}
                  className="h-8 text-xs"
                >
                  <option value="">All</option>
                  {availableLanguages.map((lang) => (
                    <option key={lang} value={lang}>
                      {lang}
                    </option>
                  ))}
                </Select>
              </div>
            </CardHeader>
            <CardContent className="p-0">
              {treeQuery.isLoading ? (
                <div className="space-y-2 p-3">
                  <Skeleton className="h-6 w-full" />
                  <Skeleton className="h-6 w-4/5" />
                  <Skeleton className="h-6 w-full" />
                </div>
              ) : files.length === 0 ? (
                <p className="p-4 text-xs text-[#B0B3BC]">No indexed files match this filter.</p>
              ) : (
                <div className="max-h-[580px] overflow-y-auto py-1">
                  {renderTree(treeNodes)}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Line-Numbered Read-Only Source Viewer */}
          <Card className="min-w-0 overflow-hidden lg:col-span-8">
            <CardHeader className="border-b border-[#2C2D30] p-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="min-w-0">
                  <CardTitle className="truncate font-mono text-xs sm:text-sm">
                    {fileContentQuery.data?.file.path ?? "Select a file to inspect"}
                  </CardTitle>
                  {fileContentQuery.data ? (
                    <p className="mt-0.5 truncate font-mono text-[10px] text-[#686B73]">
                      SHA-256: {fileContentQuery.data.file.sha256} ·{" "}
                      {fileContentQuery.data.file.line_count} lines ·{" "}
                      {fileContentQuery.data.file.size_bytes} bytes
                    </p>
                  ) : null}
                </div>

                {fileContentQuery.data ? (
                  <div className="flex flex-wrap items-center gap-1.5">
                    <form onSubmit={handleJump} className="flex items-center gap-1">
                      <Input
                        type="number"
                        min={1}
                        max={contentLines.length || 1}
                        placeholder="Line #"
                        value={jumpLine}
                        onChange={(e) => setJumpLine(e.target.value)}
                        className="h-7 w-20 px-2 font-mono text-[11px]"
                        aria-label="Jump to line number"
                      />
                      <Button type="submit" variant="ghost" size="sm" className="h-7 px-2">
                        Go
                      </Button>
                    </form>
                    <Button
                      variant={wrapLines ? "secondary" : "ghost"}
                      size="sm"
                      className="h-7 px-2"
                      onClick={() => setWrapLines((v) => !v)}
                    >
                      <WrapText className="h-3 w-3" aria-hidden="true" />
                      Wrap
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      className="h-7 px-2"
                      onClick={() => void handleCopy()}
                    >
                      {copied ? (
                        <>
                          <Check className="h-3 w-3 text-[#89D8B4]" aria-hidden="true" />
                          Copied
                        </>
                      ) : (
                        <>
                          <Copy className="h-3 w-3" aria-hidden="true" />
                          Copy
                        </>
                      )}
                    </Button>
                  </div>
                ) : null}
              </div>
            </CardHeader>
            <CardContent className="p-0">
              {!selectedFileId ? (
                <div className="p-10 text-center text-xs text-[#B0B3BC]">
                  Choose an indexed file from the tree on the left to view read-only source lines.
                </div>
              ) : fileContentQuery.isLoading ? (
                <div className="space-y-2 p-4">
                  <Skeleton className="h-5 w-full" />
                  <Skeleton className="h-5 w-3/4" />
                  <Skeleton className="h-5 w-5/6" />
                </div>
              ) : fileContentQuery.error ? (
                <div className="p-4">
                  <StatusNotice
                    tone="warning"
                    title="Preview unavailable"
                    message={
                      fileContentQuery.error instanceof Error
                        ? fileContentQuery.error.message
                        : "Cannot preview selected file."
                    }
                  />
                </div>
              ) : fileContentQuery.data ? (
                <div>
                  {fileContentQuery.data.truncated ? (
                    <div className="p-3">
                      <StatusNotice tone="info" message="Preview truncated at 512 KB." />
                    </div>
                  ) : null}
                  <div className="max-h-[580px] overflow-auto bg-[#070708] py-2 font-mono text-[12px] leading-6">
                    {contentLines.map((text, idx) => {
                      const lineNo = idx + 1;
                      const isHit =
                        activeHighlight !== null &&
                        lineNo >= activeHighlight.start &&
                        lineNo <= activeHighlight.end;
                      return (
                        <div
                          key={lineNo}
                          ref={(el) => {
                            lineRefs.current[lineNo] = el;
                          }}
                          className={`flex border-l-2 px-3 ${
                            isHit
                              ? "border-[#EFC575] bg-[#28231A]/85 text-[#F5F4EF]"
                              : "border-transparent text-[#D7D8DC] hover:bg-[#141518]"
                          }`}
                        >
                          <span
                            className={`mr-4 w-10 shrink-0 select-none text-right tabular-nums ${
                              isHit ? "text-[#EFC575]" : "text-[#686B73]"
                            }`}
                          >
                            {lineNo}
                          </span>
                          <span
                            className={
                              wrapLines ? "whitespace-pre-wrap break-all" : "whitespace-pre"
                            }
                          >
                            {text || " "}
                          </span>
                        </div>
                      );
                    })}
                  </div>
                </div>
              ) : null}
            </CardContent>
          </Card>
        </div>
      </div>
    </AppShell>
  );
}

export default function RepositoryExplorerPage(): React.ReactElement {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#0C0D0F]" />}>
      <ExplorerInner />
    </Suspense>
  );
}
