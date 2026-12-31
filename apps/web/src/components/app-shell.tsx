"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  Bot,
  Boxes,
  ChevronRight,
  Code2,
  Database,
  FileText,
  FolderGit2,
  GitBranch,
  Layers,
  LayoutDashboard,
  ListChecks,
  LogOut,
  Menu,
  Network,
  PanelLeftClose,
  PanelLeftOpen,
  Search,
  Settings,
  ShieldAlert,
  Wrench,
  X,
} from "lucide-react";
import { Button, cn } from "@codemind/ui";
import { CommandPalette } from "@/components/command-palette";
import { BrandImage } from "@/components/brand-image";
import { useAuth } from "@/components/providers";

export interface BreadcrumbItem {
  label: string;
  href?: string | undefined;
}

interface NavItem {
  href: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  matchPrefixes?: string[];
}

const NAV_GROUPS: Array<{ title: string; items: NavItem[] }> = [
  {
    title: "Workspace",
    items: [
      { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
      { href: "/workspaces", label: "Workspaces", icon: Layers },
      { href: "/projects", label: "Projects", icon: FolderGit2 },
      {
        href: "/explorer",
        label: "Explorer",
        icon: Code2,
        matchPrefixes: ["/repositories/"],
      },
    ],
  },
  {
    title: "Analyze",
    items: [
      {
        href: "/architecture",
        label: "Architecture",
        icon: Boxes,
        matchPrefixes: ["/analysis/", "/architecture"],
      },
      { href: "/dependencies", label: "Dependencies", icon: Network },
      { href: "/quality", label: "Code Quality", icon: Activity },
      { href: "/security", label: "Security", icon: ShieldAlert },
      { href: "/technical-debt", label: "Technical Debt", icon: ListChecks },
      { href: "/api-intelligence", label: "API Docs", icon: GitBranch },
      { href: "/database-schema", label: "Database", icon: Database },
    ],
  },
  {
    title: "Improve",
    items: [
      { href: "/copilot", label: "AI Copilot", icon: Bot },
      { href: "/recommendations", label: "Modernization", icon: Wrench },
      { href: "/reports", label: "Reports", icon: FileText },
    ],
  },
];

function isNavItemActive(item: NavItem, pathname: string): boolean {
  if (pathname === item.href || pathname.startsWith(`${item.href}/`)) return true;
  if (item.href === "/explorer" && pathname.startsWith("/repositories/")) return true;
  if (pathname.startsWith("/analysis/")) {
    const parts = pathname.split("/");
    const section = parts[3] ?? "";
    const map: Record<string, string> = {
      architecture: "/architecture",
      dependencies: "/dependencies",
      quality: "/quality",
      security: "/security",
      "technical-debt": "/technical-debt",
      api: "/api-intelligence",
      database: "/database-schema",
      copilot: "/copilot",
      recommendations: "/recommendations",
      reports: "/reports",
    };
    return map[section] === item.href;
  }
  return false;
}

export function AppShell({
  title,
  subtitle,
  breadcrumbs,
  actions,
  children,
}: {
  title: string;
  subtitle?: string | undefined;
  breadcrumbs?: BreadcrumbItem[] | undefined;
  actions?: React.ReactNode | undefined;
  children: React.ReactNode;
}): React.ReactElement {
  const pathname = usePathname();
  const router = useRouter();
  const { user, isLoading, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = React.useState(false);
  const [collapsed, setCollapsed] = React.useState(false);
  const [paletteOpen, setPaletteOpen] = React.useState(false);

  React.useEffect(() => {
    try {
      if (window.localStorage.getItem("cm_rail_collapsed") === "1") {
        setCollapsed(true);
      }
    } catch {
      // ignore storage errors
    }
  }, []);

  React.useEffect(() => {
    const onKey = (e: KeyboardEvent): void => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((v) => !v);
      } else if (e.key === "Escape" && mobileOpen) {
        setMobileOpen(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [mobileOpen]);

  React.useEffect(() => {
    if (!isLoading && !user) {
      router.replace("/login");
    }
  }, [isLoading, user, router]);

  const toggleCollapsed = (): void => {
    setCollapsed((prev) => {
      const next = !prev;
      try {
        window.localStorage.setItem("cm_rail_collapsed", next ? "1" : "0");
      } catch {
        // ignore storage errors
      }
      return next;
    });
  };

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#0C0D0F] text-[#B0B3BC]">
        <div className="space-y-3 text-center">
          <div className="mx-auto h-6 w-6 animate-spin rounded-full border-2 border-[#EFC575] border-t-transparent" />
          <p className="text-xs">Verifying session...</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return <div className="min-h-screen bg-[#0C0D0F]" />;
  }

  const railWidthClass = collapsed ? "lg:w-[68px]" : "lg:w-[224px]";
  const mainOffsetClass = collapsed ? "lg:pl-[68px]" : "lg:pl-[224px]";

  const renderSidebar = (isMobileDrawer: boolean): React.ReactElement => {
    const mini = collapsed && !isMobileDrawer;
    return (
      <div className="flex h-full flex-col justify-between">
        <div className="space-y-5">
          <div className={cn("flex h-12 items-center", mini ? "justify-center" : "justify-between px-1")}>
            <Link
              href="/dashboard"
              className="flex items-center gap-2.5 overflow-hidden"
              onClick={() => setMobileOpen(false)}
            >
              <span className="flex h-8 w-8 shrink-0 items-center justify-center overflow-hidden rounded-[6px] bg-black">
                <BrandImage
                  src="/brand/icon.webp"
                  alt=""
                  width={32}
                  height={32}
                  priority
                  className="h-8 w-8 object-contain"
                />
              </span>
              {!mini ? (
                <span className="truncate text-sm font-semibold tracking-tight text-[#F5F4EF]">
                  CODEMIND AI
                </span>
              ) : null}
            </Link>
            {isMobileDrawer ? (
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                className="flex h-9 w-9 items-center justify-center rounded-[6px] text-[#B0B3BC] hover:bg-[#1B1D21] hover:text-[#F5F4EF]"
                aria-label="Close navigation"
              >
                <X className="h-4 w-4" />
              </button>
            ) : null}
          </div>

          <nav aria-label="Workspace navigation" className="space-y-4">
            {NAV_GROUPS.map((group) => (
              <div key={group.title} className="space-y-1">
                {!mini ? (
                  <p className="px-2.5 pb-1 text-[10px] font-semibold uppercase tracking-[0.12em] text-[#686B73]">
                    {group.title}
                  </p>
                ) : null}
                {group.items.map((item) => {
                  const active = isNavItemActive(item, pathname);
                  const Icon = item.icon;
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setMobileOpen(false)}
                      title={mini ? item.label : undefined}
                      aria-current={active ? "page" : undefined}
                      className={cn(
                        "flex min-h-[38px] items-center rounded-[6px] border-l-2 text-xs font-medium transition-colors duration-150 lg:min-h-[34px]",
                        mini ? "justify-center px-0" : "gap-2.5 px-2.5",
                        active
                          ? "border-[#EFC575] bg-[#28231A] text-[#F5F4EF]"
                          : "border-transparent text-[#B0B3BC] hover:bg-[#141518] hover:text-[#F5F4EF]"
                      )}
                    >
                      <Icon
                        className={cn(
                          "h-4 w-4 shrink-0",
                          active ? "text-[#EFC575]" : "text-[#8D9099]"
                        )}
                        aria-hidden="true"
                      />
                      {!mini ? <span className="truncate">{item.label}</span> : null}
                    </Link>
                  );
                })}
              </div>
            ))}
          </nav>
        </div>

        <div className="space-y-2 border-t border-[#2C2D30] pt-3">
          <Link
            href="/settings"
            onClick={() => setMobileOpen(false)}
            title={mini ? "Profile & Settings" : undefined}
            aria-current={pathname === "/settings" ? "page" : undefined}
            className={cn(
              "flex min-h-[36px] items-center rounded-[6px] border-l-2 text-xs font-medium transition-colors duration-150",
              mini ? "justify-center px-0" : "gap-2.5 px-2.5",
              pathname === "/settings"
                ? "border-[#EFC575] bg-[#28231A] text-[#F5F4EF]"
                : "border-transparent text-[#B0B3BC] hover:bg-[#141518] hover:text-[#F5F4EF]"
            )}
          >
            <Settings className="h-4 w-4 shrink-0" aria-hidden="true" />
            {!mini ? <span>Settings</span> : null}
          </Link>

          {!mini ? (
            <div className="px-2.5 py-1">
              <p className="truncate text-xs font-medium text-[#F5F4EF]">{user.full_name}</p>
              <p className="truncate text-[11px] text-[#B0B3BC]">{user.email}</p>
            </div>
          ) : null}

          <Button
            variant="outline"
            size="sm"
            className={cn("w-full", mini ? "px-0" : "justify-start")}
            title={mini ? "Sign out" : undefined}
            onClick={async () => {
              await logout();
              router.push("/login");
            }}
          >
            <LogOut className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            {!mini ? <span>Sign out</span> : null}
          </Button>
        </div>
      </div>
    );
  };

  return (
    <div className="min-h-screen bg-[#0C0D0F] text-[#F5F4EF]">
      {/* Desktop Rail */}
      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-30 hidden overflow-y-auto border-r border-[#2C2D30] bg-[#070708] p-3 transition-[width] duration-150 lg:block",
          railWidthClass
        )}
      >
        {renderSidebar(false)}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen ? (
        <div className="fixed inset-0 z-50 flex lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation menu">
          <div
            className="fixed inset-0 bg-[#070708]/80 backdrop-blur-[2px]"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-10 w-[264px] max-w-[85vw] overflow-y-auto border-r border-[#2C2D30] bg-[#070708] p-4">
            {renderSidebar(true)}
          </aside>
        </div>
      ) : null}

      <div className={cn("min-w-0 transition-[padding] duration-150", mainOffsetClass)}>
        <header className="sticky top-0 z-20 border-b border-[#2C2D30] bg-[#0C0D0F]/95 backdrop-blur-sm">
          <div className="mx-auto flex min-h-[64px] max-w-[1440px] flex-wrap items-center justify-between gap-3 px-4 py-2.5 sm:px-6">
            <div className="flex min-w-0 items-center gap-2.5">
              <button
                type="button"
                onClick={() => setMobileOpen(true)}
                className="flex h-10 w-10 items-center justify-center rounded-[7px] border border-[#2C2D30] text-[#F5F4EF] hover:bg-[#1B1D21] lg:hidden"
                aria-label="Open navigation"
              >
                <Menu className="h-4 w-4" />
              </button>
              <button
                type="button"
                onClick={toggleCollapsed}
                className="hidden h-8 w-8 items-center justify-center rounded-[6px] border border-transparent text-[#B0B3BC] hover:border-[#2C2D30] hover:bg-[#1B1D21] hover:text-[#F5F4EF] lg:flex"
                aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
                title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
              >
                {collapsed ? (
                  <PanelLeftOpen className="h-4 w-4" />
                ) : (
                  <PanelLeftClose className="h-4 w-4" />
                )}
              </button>

              <div className="min-w-0">
                {breadcrumbs && breadcrumbs.length > 0 ? (
                  <nav aria-label="Breadcrumb" className="mb-0.5 flex flex-wrap items-center gap-1 text-[11px] text-[#B0B3BC]">
                    {breadcrumbs.map((bc, idx) => (
                      <React.Fragment key={`${bc.label}-${idx}`}>
                        {idx > 0 ? (
                          <ChevronRight className="h-3 w-3 shrink-0 text-[#686B73]" aria-hidden="true" />
                        ) : null}
                        {bc.href ? (
                          <Link href={bc.href} className="truncate hover:text-[#EFC575]">
                            {bc.label}
                          </Link>
                        ) : (
                          <span className="truncate text-[#F5F4EF]">{bc.label}</span>
                        )}
                      </React.Fragment>
                    ))}
                  </nav>
                ) : null}
                <h1 className="truncate text-lg font-semibold tracking-tight text-[#F5F4EF] sm:text-xl">
                  {title}
                </h1>
                {subtitle ? (
                  <p className="truncate text-xs text-[#B0B3BC]">{subtitle}</p>
                ) : null}
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={() => setPaletteOpen(true)}
                className="inline-flex h-8 items-center gap-2 rounded-[7px] border border-[#2C2D30] bg-[#141518] px-2.5 text-xs text-[#B0B3BC] transition-colors hover:border-[#686B73] hover:text-[#F5F4EF]"
                aria-label="Search workspaces and runs (Ctrl+K)"
              >
                <Search className="h-3.5 w-3.5" aria-hidden="true" />
                <span className="hidden sm:inline">Search...</span>
                <kbd className="hidden rounded border border-[#2C2D30] bg-[#0C0D0F] px-1 text-[10px] text-[#686B73] md:inline">
                  Ctrl+K
                </kbd>
              </button>
              {actions}
            </div>
          </div>
        </header>

        <main id="main-content" className="mx-auto min-w-0 max-w-[1440px] overflow-x-hidden px-4 py-6 sm:px-6">
          {children}
        </main>
      </div>

      <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} />
    </div>
  );
}
