"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { FolderGit2, Layers, Search, ArrowRight, X, Activity } from "lucide-react";
import { apiClient } from "@/lib/api";

interface PaletteItem {
  id: string;
  group: string;
  label: string;
  meta: string;
  href: string;
  icon: "page" | "workspace" | "project" | "run";
}

const STATIC_PAGES: PaletteItem[] = [
  { id: "p-dash", group: "Navigation", label: "Overview", meta: "/dashboard", href: "/dashboard", icon: "page" },
  { id: "p-ws", group: "Navigation", label: "Workspaces", meta: "/workspaces", href: "/workspaces", icon: "page" },
  { id: "p-proj", group: "Navigation", label: "Projects", meta: "/projects", href: "/projects", icon: "page" },
  { id: "p-exp", group: "Navigation", label: "Repository Explorer", meta: "/explorer", href: "/explorer", icon: "page" },
  { id: "p-arch", group: "Analyze", label: "Architecture", meta: "/architecture", href: "/architecture", icon: "page" },
  { id: "p-dep", group: "Analyze", label: "Dependencies", meta: "/dependencies", href: "/dependencies", icon: "page" },
  { id: "p-qual", group: "Analyze", label: "Code Quality", meta: "/quality", href: "/quality", icon: "page" },
  { id: "p-sec", group: "Analyze", label: "Security", meta: "/security", href: "/security", icon: "page" },
  { id: "p-debt", group: "Analyze", label: "Technical Debt", meta: "/technical-debt", href: "/technical-debt", icon: "page" },
  { id: "p-api", group: "Analyze", label: "API Intelligence", meta: "/api-intelligence", href: "/api-intelligence", icon: "page" },
  { id: "p-db", group: "Analyze", label: "Database Schema", meta: "/database-schema", href: "/database-schema", icon: "page" },
  { id: "p-cop", group: "Improve", label: "AI Copilot", meta: "/copilot", href: "/copilot", icon: "page" },
  { id: "p-rec", group: "Improve", label: "Modernization", meta: "/recommendations", href: "/recommendations", icon: "page" },
  { id: "p-rep", group: "Improve", label: "Reports", meta: "/reports", href: "/reports", icon: "page" },
  { id: "p-set", group: "Account", label: "Profile & Settings", meta: "/settings", href: "/settings", icon: "page" },
];

export function CommandPalette({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}): React.ReactElement | null {
  const router = useRouter();
  const [query, setQuery] = React.useState("");
  const [activeIndex, setActiveIndex] = React.useState(0);
  const inputRef = React.useRef<HTMLInputElement>(null);

  const summaryQuery = useQuery({
    queryKey: ["navigation-summary"],
    queryFn: () => apiClient.getNavigationSummary(),
    enabled: open,
    staleTime: 30_000,
  });

  React.useEffect(() => {
    if (open) {
      setQuery("");
      setActiveIndex(0);
      window.setTimeout(() => inputRef.current?.focus(), 20);
    }
  }, [open]);

  const items = React.useMemo(() => {
    const all: PaletteItem[] = [...STATIC_PAGES];
    const data = summaryQuery.data;
    if (data) {
      for (const ws of data.workspaces) {
        all.push({
          id: `ws-${ws.id}`,
          group: "Workspaces",
          label: ws.name,
          meta: `${ws.project_count} projects · ${ws.role}`,
          href: `/workspaces/${ws.id}`,
          icon: "workspace",
        });
      }
      for (const p of data.recent_projects) {
        all.push({
          id: `proj-${p.id}`,
          group: "Projects",
          label: p.name,
          meta: `${p.workspace_name} · ${p.status}`,
          href: `/projects/${p.id}`,
          icon: "project",
        });
      }
      for (const r of data.recent_runs.slice(0, 15)) {
        all.push({
          id: `run-${r.id}`,
          group: "Recent Runs",
          label: `${r.repository_name} (${r.id.slice(0, 8)})`,
          meta: `${r.project_name} · ${r.status}`,
          href:
            r.status === "COMPLETED"
              ? `/analysis/${r.id}/architecture`
              : `/projects/${r.project_id}`,
          icon: "run",
        });
      }
    }
    const q = query.trim().toLowerCase();
    if (!q) return all.slice(0, 18);
    return all
      .filter(
        (it) =>
          it.label.toLowerCase().includes(q) ||
          it.meta.toLowerCase().includes(q) ||
          it.group.toLowerCase().includes(q)
      )
      .slice(0, 20);
  }, [summaryQuery.data, query]);

  React.useEffect(() => {
    setActiveIndex(0);
  }, [query]);

  React.useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent): void => {
      if (e.key === "Escape") {
        e.preventDefault();
        onClose();
      } else if (e.key === "ArrowDown") {
        e.preventDefault();
        setActiveIndex((i) => (items.length ? (i + 1) % items.length : 0));
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        setActiveIndex((i) => (items.length ? (i - 1 + items.length) % items.length : 0));
      } else if (e.key === "Enter" && items[activeIndex]) {
        e.preventDefault();
        const target = items[activeIndex]!;
        onClose();
        router.push(target.href);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, items, activeIndex, onClose, router]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-[70] flex items-start justify-center px-4 pt-[12vh]"
      role="dialog"
      aria-modal="true"
      aria-label="Quick navigation search"
    >
      <div
        className="fixed inset-0 bg-[#070708]/80 backdrop-blur-[2px]"
        onClick={onClose}
        aria-hidden="true"
      />
      <div className="relative z-10 w-full max-w-xl overflow-hidden rounded-[12px] border border-[#2C2D30] bg-[#141518] shadow-2xl">
        <div className="flex items-center gap-2.5 border-b border-[#2C2D30] px-4 py-3">
          <Search className="h-4 w-4 shrink-0 text-[#EFC575]" aria-hidden="true" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search workspaces, projects, runs, or views..."
            className="w-full bg-transparent text-sm text-[#F5F4EF] placeholder:text-[#686B73] focus:outline-none"
            aria-label="Search navigation targets"
          />
          <button
            type="button"
            onClick={onClose}
            aria-label="Close command palette"
            className="rounded-[6px] p-1 text-[#B0B3BC] hover:bg-[#1B1D21] hover:text-[#F5F4EF]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <ul
          className="max-h-[55vh] divide-y divide-[#2C2D30]/60 overflow-y-auto p-1.5"
          role="listbox"
        >
          {items.length === 0 ? (
            <li className="px-3 py-6 text-center text-xs text-[#B0B3BC]">
              No matching workspaces, projects, or views.
            </li>
          ) : (
            items.map((item, idx) => {
              const selected = idx === activeIndex;
              const Icon =
                item.icon === "workspace"
                  ? Layers
                  : item.icon === "project"
                    ? FolderGit2
                    : item.icon === "run"
                      ? Activity
                      : ArrowRight;
              return (
                <li key={item.id} role="option" aria-selected={selected}>
                  <button
                    type="button"
                    onMouseEnter={() => setActiveIndex(idx)}
                    onClick={() => {
                      onClose();
                      router.push(item.href);
                    }}
                    className={`flex w-full items-center justify-between gap-3 rounded-[7px] px-3 py-2 text-left text-xs transition-colors ${
                      selected
                        ? "bg-[#28231A] text-[#F5F4EF]"
                        : "text-[#B0B3BC] hover:bg-[#1B1D21]"
                    }`}
                  >
                    <span className="flex min-w-0 items-center gap-2.5">
                      <Icon
                        className={`h-3.5 w-3.5 shrink-0 ${
                          selected ? "text-[#EFC575]" : "text-[#686B73]"
                        }`}
                        aria-hidden="true"
                      />
                      <span className="truncate font-medium text-[#F5F4EF]">
                        {item.label}
                      </span>
                      <span className="hidden rounded border border-[#2C2D30] bg-[#0C0D0F] px-1.5 py-0.5 text-[10px] text-[#B0B3BC] sm:inline">
                        {item.group}
                      </span>
                    </span>
                    <span className="shrink-0 truncate font-mono text-[11px] text-[#B0B3BC]">
                      {item.meta}
                    </span>
                  </button>
                </li>
              );
            })
          )}
        </ul>
      </div>
    </div>
  );
}
