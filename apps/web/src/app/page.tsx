import Link from "next/link";
import {
  ArrowRight,
  Bot,
  Boxes,
  Code2,
  Database,
  Lock,
  Network,
  ShieldCheck,
} from "lucide-react";
import { Badge, Button, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@codemind/ui";

const CAPABILITIES = [
  {
    icon: Boxes,
    title: "Architecture & Dependency Graphs",
    description:
      "Extract modules, services, controllers, and internal import edges from real ASTs with traceable file evidence.",
    badge: "Phase 3 & 5",
  },
  {
    icon: ShieldCheck,
    title: "Security & Vulnerability Intelligence",
    description:
      "Controlled Semgrep and OSV-Scanner integration with normalized severity, confidence, and false-positive workflows.",
    badge: "Phase 4",
  },
  {
    icon: Database,
    title: "API & Database Schema Discovery",
    description:
      "Detect HTTP routes, request/response models, and declared vs. inferred ORM/SQL entity relationships.",
    badge: "Phase 5",
  },
  {
    icon: Bot,
    title: "Evidence-Grounded AI Copilot",
    description:
      "Repository-aware Q&A via pgvector RAG and LangGraph with mandatory file/line citations and strict opt-in privacy.",
    badge: "Phase 6",
  },
  {
    icon: Network,
    title: "Technical Debt & Change Impact",
    description:
      "Prioritize maintenance hotspots and estimate static/heuristic blast radius before modifying core modules.",
    badge: "Phase 4 & 7",
  },
  {
    icon: Lock,
    title: "Static-Only Untrusted Isolation",
    description:
      "Analyzed repositories are never executed. Multi-tenant RBAC and archive safeguards protect every workspace.",
    badge: "Enforced Now",
  },
];

export default function LandingPage(): React.ReactElement {
  return (
    <div className="min-h-screen bg-[#060b16] text-slate-100">
      <header className="border-b border-slate-800/80 bg-[#060b16]/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-md border border-blue-500/40 bg-blue-600/20 text-blue-400">
              <Code2 className="h-4 w-4" />
            </div>
            <span className="text-sm font-semibold tracking-tight">CODEMIND AI</span>
          </Link>

          <nav className="hidden items-center gap-6 text-sm text-slate-300 md:flex">
            <a href="#capabilities" className="hover:text-white">
              Capabilities
            </a>
            <a href="#security" className="hover:text-white">
              Security Model
            </a>
            <a href="#languages" className="hover:text-white">
              Languages
            </a>
          </nav>

          <div className="flex items-center gap-2">
            <Link href="/login">
              <Button variant="ghost" size="sm">
                Sign in
              </Button>
            </Link>
            <Link href="/register">
              <Button variant="primary" size="sm">
                Create account
              </Button>
            </Link>
          </div>
        </div>
      </header>

      <main>
        <section className="mx-auto max-w-6xl px-4 py-20 sm:px-6">
          <div className="max-w-3xl space-y-6">
            <Badge tone="blue">Phase 1 Active — Identity, RBAC &amp; Workspaces</Badge>
            <h1 className="text-3xl font-semibold tracking-tight text-slate-50 sm:text-5xl">
              Understand. Analyze. Visualize. Secure. Modernize.
            </h1>
            <p className="text-base leading-relaxed text-slate-400 sm:text-lg">
              CODEMIND AI is a software engineering intelligence platform that unifies
              deterministic static analysis, security scanning, architecture extraction, and
              evidence-grounded AI reasoning for complex repositories.
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-2">
              <Link href="/register">
                <Button variant="primary" size="lg">
                  Create Workspace
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link href="/login">
                <Button variant="outline" size="lg">
                  Sign in to Console
                </Button>
              </Link>
            </div>
          </div>
        </section>

        <section id="capabilities" className="border-t border-slate-800/80 bg-[#0b1120]/60 py-16">
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <div className="mb-10 max-w-2xl">
              <h2 className="text-2xl font-semibold tracking-tight text-slate-100">
                Unified Engineering Knowledge Model
              </h2>
              <p className="mt-2 text-sm text-slate-400">
                Every architectural node, vulnerability, and AI explanation traces back to
                measured repository evidence—never fabricated metrics.
              </p>
            </div>

            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {CAPABILITIES.map((item) => {
                const Icon = item.icon;
                return (
                  <Card key={item.title} className="bg-slate-900/70">
                    <CardHeader>
                      <div className="mb-2 flex items-center justify-between">
                        <div className="rounded-md border border-slate-700 bg-slate-800/80 p-2 text-blue-400">
                          <Icon className="h-4 w-4" />
                        </div>
                        <Badge tone={item.badge === "Enforced Now" ? "green" : "neutral"}>
                          {item.badge}
                        </Badge>
                      </div>
                      <CardTitle>{item.title}</CardTitle>
                      <CardDescription>{item.description}</CardDescription>
                    </CardHeader>
                  </Card>
                );
              })}
            </div>
          </div>
        </section>

        <section id="security" className="border-t border-slate-800/80 py-16">
          <div className="mx-auto grid max-w-6xl gap-8 px-4 sm:px-6 lg:grid-cols-2">
            <div className="space-y-4">
              <Badge tone="violet">Security &amp; Privacy First</Badge>
              <h2 className="text-2xl font-semibold tracking-tight">
                Strict Tenant Isolation &amp; Untrusted Code Safety
              </h2>
              <p className="text-sm leading-relaxed text-slate-400">
                Backend RBAC enforces workspace boundaries on every query across{" "}
                <code className="text-slate-200">WORKSPACE_OWNER</code>,{" "}
                <code className="text-slate-200">ADMIN</code>,{" "}
                <code className="text-slate-200">DEVELOPER</code>, and{" "}
                <code className="text-slate-200">VIEWER</code> roles.
              </p>
            </div>

            <Card id="languages">
              <CardHeader>
                <CardTitle>Initial Analysis Language Scope</CardTitle>
                <CardDescription>
                  Extensible adapter architecture with transparent support tiers.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div className="flex items-center justify-between border-b border-slate-800 pb-2">
                  <span>Python (Django, Flask, FastAPI)</span>
                  <Badge tone="blue">Primary Target</Badge>
                </div>
                <div className="flex items-center justify-between border-b border-slate-800 pb-2">
                  <span>TypeScript (Next.js, NestJS, React, Angular)</span>
                  <Badge tone="blue">Primary Target</Badge>
                </div>
                <div className="flex items-center justify-between">
                  <span>JavaScript (React, Express, Vue)</span>
                  <Badge tone="blue">Primary Target</Badge>
                </div>
              </CardContent>
            </Card>
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-800/80 py-8 text-xs text-slate-500">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 sm:px-6">
          <span>CODEMIND AI — B.Sc. Software Engineering Intelligence Platform</span>
          <div className="flex items-center gap-4">
            <Link href="/login" className="hover:text-slate-300">
              Sign in
            </Link>
            <Link href="/register" className="hover:text-slate-300">
              Register
            </Link>
            <Link href="/forgot-password" className="hover:text-slate-300">
              Reset password
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
