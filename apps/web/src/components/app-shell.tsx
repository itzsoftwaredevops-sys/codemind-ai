"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  Bot,
  Boxes,
  Code2,
  Database,
  FileText,
  FolderGit2,
  GitBranch,
  Layers,
  LayoutDashboard,
  LogOut,
  Menu,
  Network,
  Settings,
  ShieldAlert,
  Wrench,
  X,
} from "lucide-react";
import { Badge, Button, cn } from "@codemind/ui";
import { useAuth } from "@/components/providers";

interface NavItem {
  href: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  phaseBadge?: string;
}

const ACTIVE_NAV: NavItem[] = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/workspaces", label: "Workspaces", icon: Layers },
  { href: "/projects", label: "Projects", icon: FolderGit2 },
  { href: "/explorer", label: "Repository Explorer", icon: Code2 },
  { href: "/settings", label: "Profile & Settings", icon: Settings },
];

const UPCOMING_NAV: NavItem[] = [
  { href: "/modules/architecture", label: "Architecture", icon: Boxes, phaseBadge: "Phase 5" },
  { href: "/modules/dependencies", label: "Dependencies", icon: Network, phaseBadge: "Phase 3" },
  { href: "/modules/quality", label: "Code Quality", icon: Activity, phaseBadge: "Phase 3" },
  { href: "/modules/security", label: "Security", icon: ShieldAlert, phaseBadge: "Phase 4" },
  { href: "/modules/api", label: "API Intelligence", icon: GitBranch, phaseBadge: "Phase 5" },
  { href: "/modules/database", label: "Database Schema", icon: Database, phaseBadge: "Phase 5" },
  { href: "/modules/copilot", label: "AI Copilot", icon: Bot, phaseBadge: "Phase 6" },
  { href: "/modules/refactoring", label: "Modernization", icon: Wrench, phaseBadge: "Phase 7" },
  { href: "/modules/reports", label: "Reports", icon: FileText, phaseBadge: "Phase 8" },
];

export function AppShell({
  title,
  subtitle,
  actions,
  children,
}: {
  title: string;
  subtitle?: string | undefined;
  actions?: React.ReactNode | undefined;
  children: React.ReactNode;
}): React.ReactElement {
  const pathname = usePathname();
  const router = useRouter();
  const { user, isLoading, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = React.useState(false);

  React.useEffect(() => {
    if (!isLoading && !user) {
      router.replace("/login");
    }
  }, [isLoading, user, router]);

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#060b16] text-slate-400">
        <div className="space-y-2 text-center">
          <div className="mx-auto h-6 w-6 animate-spin rounded-full border-2 border-blue-500 border-t-transparent" />
          <p className="text-xs">Verifying session...</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return <div className="min-h-screen bg-[#060b16]" />;
  }

  const sidebarContent = (
    <div className="flex h-full flex-col justify-between">
      <div className="space-y-6">
        <div className="flex items-center justify-between px-2">
          <Link href="/dashboard" className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-md border border-blue-500/40 bg-blue-600/20 text-blue-400">
              <Code2 className="h-4 w-4" />
            </div>
            <div>
              <span className="block text-sm font-semibold tracking-tight text-slate-100">
                CODEMIND AI
              </span>
              <span className="block text-[10px] uppercase tracking-wider text-slate-400">
                Intelligence Platform
              </span>
            </div>
          </Link>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            className="rounded p-1 text-slate-400 hover:bg-slate-800 lg:hidden"
            aria-label="Close navigation"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <nav className="space-y-1">
          <p className="px-2 pb-1 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            Core Platform
          </p>
          {ACTIVE_NAV.map((item) => {
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className={cn(
                  "flex items-center justify-between rounded-md px-2.5 py-2 text-sm transition-colors",
                  active
                    ? "bg-blue-600/15 font-medium text-blue-300 border border-blue-500/30"
                    : "text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent"
                )}
              >
                <span className="flex items-center gap-2.5">
                  <Icon className="h-4 w-4 shrink-0" />
                  {item.label}
                </span>
              </Link>
            );
          })}
        </nav>

        <nav className="space-y-1">
          <p className="px-2 pb-1 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            Analysis Modules
          </p>
          {UPCOMING_NAV.map((item) => {
            const active = pathname === item.href;
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className={cn(
                  "flex items-center justify-between rounded-md px-2.5 py-1.5 text-xs transition-colors",
                  active
                    ? "bg-slate-800 text-slate-100"
                    : "text-slate-400 hover:bg-slate-800/50 hover:text-slate-200"
                )}
              >
                <span className="flex items-center gap-2">
                  <Icon className="h-3.5 w-3.5 shrink-0" />
                  {item.label}
                </span>
                {item.phaseBadge ? <Badge tone="neutral">{item.phaseBadge}</Badge> : null}
              </Link>
            );
          })}
        </nav>
      </div>

      <div className="border-t border-slate-800 pt-4">
        <div className="mb-3 px-2">
          <p className="truncate text-sm font-medium text-slate-200">{user.full_name}</p>
          <p className="truncate text-xs text-slate-400">{user.email}</p>
        </div>
        <Button
          variant="outline"
          size="sm"
          className="w-full justify-start"
          onClick={async () => {
            await logout();
            router.push("/login");
          }}
        >
          <LogOut className="h-3.5 w-3.5" />
          Sign out
        </Button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-[#060b16] text-slate-100">
      <aside className="fixed inset-y-0 left-0 hidden w-64 border-r border-slate-800/90 bg-[#0b1120] p-4 lg:block">
        {sidebarContent}
      </aside>

      {mobileOpen ? (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/60"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 w-64 border-r border-slate-800 bg-[#0b1120] p-4">
            {sidebarContent}
          </aside>
        </div>
      ) : null}

      <div className="lg:pl-64">
        <header className="sticky top-0 z-30 border-b border-slate-800/90 bg-[#060b16]/90 backdrop-blur">
          <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-4 sm:px-6">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setMobileOpen(true)}
                className="rounded-md border border-slate-800 p-2 text-slate-300 hover:bg-slate-800 lg:hidden"
                aria-label="Open navigation"
              >
                <Menu className="h-4 w-4" />
              </button>
              <div>
                <h1 className="text-lg font-semibold tracking-tight text-slate-100">
                  {title}
                </h1>
                {subtitle ? <p className="text-xs text-slate-400">{subtitle}</p> : null}
              </div>
            </div>
            {actions ? <div className="flex items-center gap-2">{actions}</div> : null}
          </div>
        </header>

        <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">{children}</main>
      </div>
    </div>
  );
}
