"use client";

import * as React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, CheckCircle2, FileCode2, Lock, ShieldCheck } from "lucide-react";
import { buttonClasses, Badge } from "@codemind/ui";
import { PublicHeroTrace } from "@/components/public-hero-trace";
import { BrandImage } from "@/components/brand-image";
import { useAuth } from "@/components/providers";
import { apiClient } from "@/lib/api";
import sampleData from "@/data/public-sample.json";

const WORKFLOW_STEPS = [
  {
    number: "01",
    title: "Repository",
    detail:
      "Import a ZIP archive or read-only GitHub snapshot. Archives undergo Zip Slip, symlink, size, and file-count checks before indexing.",
  },
  {
    number: "02",
    title: "Static analysis",
    detail:
      "Python AST and Tree-sitter JS/TS/TSX adapters extract symbols, imports, complexity, duplication, and manifests without executing target code.",
  },
  {
    number: "03",
    title: "Architecture",
    detail:
      "Directed dependency graphs, layers, API endpoints, and declared vs. inferred database relationships stay anchored to exact source lines.",
  },
  {
    number: "04",
    title: "Risk detection",
    detail:
      "Controlled Semgrep, OSV-Scanner, and native rule checks separate executed findings, heuristic debt estimates, and unavailable tools.",
  },
  {
    number: "05",
    title: "Recommendations",
    detail:
      "Review refactoring plans, starter test scaffolds, change-impact blast radius, grounded Copilot citations, and 13-section reports.",
  },
];

const LANGUAGE_MATRIX = [
  {
    language: "Python",
    status: "FULL",
    detail: "Python AST + Tree-sitter fallback, FastAPI/Flask/Django route extraction, SQLAlchemy schema, Semgrep/OSV rules",
  },
  {
    language: "TypeScript",
    status: "FULL",
    detail: "Tree-sitter TS/TSX, Express/NestJS/Next.js routes, Prisma schema, internal module import resolution",
  },
  {
    language: "JavaScript",
    status: "FULL",
    detail: "Tree-sitter JS/JSX, Express/React/Next.js detection, manifest dependencies, static rule checks",
  },
  {
    language: "Java, Go, PHP, C/C++, C#, Rust, Solidity, Kotlin",
    status: "DETECTED_ONLY",
    detail: "Language and manifest detection only. Full AST adapters are planned future work.",
  },
];

const FAQS = [
  {
    q: "Does CODEMIND AI execute uploaded repository code?",
    a: "No. Uploaded ZIP archives and connected GitHub snapshots are analyzed strictly as untrusted static text. No installs, builds, eval, or scripts are executed.",
  },
  {
    q: "Is repository source code sent to external AI providers automatically?",
    a: "No. Workspace AI egress defaults to off. Local extractive mode answers questions deterministically from repository embeddings and static facts with zero external transmission.",
  },
  {
    q: "Is the interactive example on this page real customer data?",
    a: "No. It is an isolated, redistributable TypeScript fixture (billing-sample-service) generated reproducibly from tests/fixtures/public_sample_repo/ with scripts/generate_public_sample.py.",
  },
  {
    q: "What happens if an external scanner is unavailable?",
    a: "The scanner explicitly reports TOOL_UNAVAILABLE or ERROR. Missing scanner coverage is never shown as a green all-clear or counted as a resolved finding during comparison.",
  },
];

export default function LandingPage(): React.ReactElement {
  const { user } = useAuth();
  const capsQuery = useQuery({
    queryKey: ["public-capabilities"],
    queryFn: () => apiClient.getCapabilities(),
    staleTime: 300_000,
    retry: false,
  });

  const inviteOnly = capsQuery.data?.invite_only_registration === true;

  return (
    <div className="min-h-screen overflow-x-hidden bg-[#0C0D0F] text-[#F5F4EF]">
      {/* Slim Header */}
      <header className="sticky top-0 z-40 border-b border-[#2C2D30] bg-[#070708]/95 backdrop-blur-sm">
        <div className="mx-auto flex h-16 max-w-[1280px] items-center justify-between gap-4 px-4 sm:px-6">
          <Link href="/" className="flex shrink-0 items-center gap-2">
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
            <span className="whitespace-nowrap text-xs font-semibold tracking-tight text-[#F5F4EF] sm:text-sm">
              CODEMIND AI
            </span>
          </Link>

          <nav aria-label="Primary navigation" className="hidden items-center gap-6 text-sm text-[#B0B3BC] md:flex">
            <a href="#product" className="transition-colors hover:text-[#F5F4EF]">
              Product
            </a>
            <a href="#languages" className="transition-colors hover:text-[#F5F4EF]">
              Languages
            </a>
            <a href="#privacy" className="transition-colors hover:text-[#F5F4EF]">
              Privacy
            </a>
            <a href="#faq" className="transition-colors hover:text-[#F5F4EF]">
              Docs
            </a>
          </nav>

          <div className="flex items-center gap-2">
            {user ? (
              <Link href="/dashboard" className={buttonClasses({ variant: "primary", size: "sm" })}>
                Resume workspace
                <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
            ) : (
              <>
                <Link href="/login" className={buttonClasses({ variant: "ghost", size: "sm" })}>
                  Sign in
                </Link>
                <Link href="/register" className={buttonClasses({ variant: "primary", size: "sm" })}>
                  {inviteOnly ? "Enter with invite" : "Create account"}
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main id="main-content">
        {/* First Screen Hero Scene */}
        <section className="border-b border-[#2C2D30] bg-[#070708]">
          <div className="mx-auto grid max-w-[1280px] items-start gap-10 px-4 py-12 sm:px-6 lg:min-h-[720px] lg:grid-cols-12 lg:gap-12 lg:py-16">
            <div className="min-w-0 space-y-6 lg:col-span-5 lg:pt-6">
              <div className="space-y-4">
                <p className="font-mono text-xs uppercase tracking-[0.14em] text-[#B0B3BC]">
                  Repository Intelligence
                </p>
                <h1 className="break-words text-[34px] font-semibold leading-[1.06] tracking-[-0.03em] text-[#F5F4EF] sm:text-[48px] lg:min-h-[116px] lg:text-[52px]">
                  See what your code{" "}
                  <span className="text-[#EFC575]">depends on.</span>
                </h1>
                <p className="min-h-[78px] max-w-[48ch] text-base leading-relaxed text-[#B0B3BC] lg:min-h-[78px]">
                  Map an unfamiliar repository, trace changes across modules and check
                  each recommendation against the source.
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-3 pt-1">
                <a
                  href="#sample-trace"
                  className={buttonClasses({ variant: "primary", size: "lg" })}
                >
                  Explore a sample
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </a>
                {user ? (
                  <Link
                    href="/dashboard"
                    className={buttonClasses({ variant: "outline", size: "lg" })}
                  >
                    Open dashboard
                  </Link>
                ) : (
                  <Link
                    href={inviteOnly ? "/login" : "/register"}
                    className={buttonClasses({ variant: "outline", size: "lg" })}
                  >
                    {inviteOnly ? "Sign in" : "Create workspace"}
                  </Link>
                )}
              </div>

              <p className="text-xs text-[#B0B3BC]">
                {inviteOnly
                  ? "Private beta access is currently invitation-only. Existing members can sign in above."
                  : "Static-only analysis. Submitted repositories are never executed."}
              </p>

              <dl className="grid grid-cols-3 gap-4 border-t border-[#2C2D30] pt-5 text-xs tabular-nums">
                <div>
                  <dt className="text-[#B0B3BC]">Sample files</dt>
                  <dd className="mt-1 font-mono text-sm font-semibold text-[#F5F4EF]">
                    {sampleData.summary.files_indexed} indexed
                  </dd>
                </div>
                <div>
                  <dt className="text-[#B0B3BC]">Pricing fan-in</dt>
                  <dd className="mt-1 font-mono text-sm font-semibold text-[#F5F4EF]">
                    {sampleData.summary.pricing_fan_in} callers
                  </dd>
                </div>
                <div>
                  <dt className="text-[#B0B3BC]">Complexity</dt>
                  <dd className="mt-1 font-mono text-sm font-semibold text-[#F5F4EF]">
                    CC {sampleData.summary.pricing_function_complexity}
                  </dd>
                </div>
              </dl>
            </div>

            <div className="min-w-0 lg:col-span-7">
              <PublicHeroTrace sectionId="sample-trace" />
            </div>
          </div>
        </section>

        {/* Five-Step Sequence */}
        <section id="product" className="mx-auto max-w-[1280px] px-4 py-16 sm:px-6 lg:py-20">
          <div className="mb-10 max-w-2xl space-y-2">
            <p className="font-mono text-xs uppercase tracking-[0.12em] text-[#EFC575]">
              One trace, end to end
            </p>
            <h2 className="text-2xl font-semibold tracking-tight text-[#F5F4EF] sm:text-3xl">
              From imported archive to reviewable action
            </h2>
            <p className="text-sm leading-relaxed text-[#B0B3BC]">
              Every view separates measured repository facts from heuristic estimates and
              AI interpretations.
            </p>
          </div>

          <div className="grid gap-4 md:grid-cols-5">
            {WORKFLOW_STEPS.map((step, idx) => (
              <div
                key={step.number}
                className="relative flex flex-col justify-between rounded-[10px] border border-[#2C2D30] bg-[#141518] p-4"
              >
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs font-semibold text-[#EFC575]">
                      {step.number}
                    </span>
                    {idx < WORKFLOW_STEPS.length - 1 ? (
                      <span
                        className="hidden h-px flex-1 bg-[#2C2D30] md:ml-3 md:block"
                        aria-hidden="true"
                      />
                    ) : null}
                  </div>
                  <h3 className="text-sm font-semibold text-[#F5F4EF]">{step.title}</h3>
                  <p className="text-xs leading-relaxed text-[#B0B3BC]">{step.detail}</p>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Intact Brand Cover Banner Showcase */}
        <section className="border-y border-[#2C2D30] bg-[#070708] py-14">
          <div className="mx-auto max-w-[1080px] px-4 sm:px-6">
            <div className="overflow-hidden rounded-[12px] border border-[#2C2D30] bg-black">
              <BrandImage
                src="/brand/cover-banner.webp"
                alt="CODEMIND AI platform workflow diagram from Repository Ingestion through Modernization Recommendations"
                width={1080}
                height={602}
                className="block h-auto w-full"
              />
            </div>
          </div>
        </section>

        {/* Language Coverage */}
        <section id="languages" className="mx-auto max-w-[1280px] px-4 py-16 sm:px-6">
          <div className="mb-8 max-w-2xl space-y-2">
            <h2 className="text-2xl font-semibold tracking-tight text-[#F5F4EF]">
              Language and framework coverage
            </h2>
            <p className="text-sm text-[#B0B3BC]">
              Full AST parsing and intelligence extraction cover Python, TypeScript, and
              JavaScript. Other languages are explicitly labeled as detected-only.
            </p>
          </div>

          <div className="overflow-x-auto rounded-[10px] border border-[#2C2D30] bg-[#141518]">
            <table className="w-full border-collapse text-left text-sm">
              <thead className="border-b border-[#2C2D30] bg-[#1B1D21]/80 text-xs uppercase tracking-wider text-[#B0B3BC]">
                <tr>
                  <th className="px-4 py-3 font-semibold">Language</th>
                  <th className="px-4 py-3 font-semibold">Support Tier</th>
                  <th className="px-4 py-3 font-semibold">Verified Capabilities</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#2C2D30]">
                {LANGUAGE_MATRIX.map((row) => (
                  <tr key={row.language}>
                    <td className="px-4 py-3 font-medium text-[#F5F4EF]">{row.language}</td>
                    <td className="px-4 py-3">
                      <Badge tone={row.status === "FULL" ? "success" : "neutral"}>
                        {row.status}
                      </Badge>
                    </td>
                    <td className="px-4 py-3 text-xs leading-relaxed text-[#B0B3BC]">
                      {row.detail}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        {/* Security & Privacy */}
        <section id="privacy" className="border-t border-[#2C2D30] bg-[#070708] py-16">
          <div className="mx-auto grid max-w-[1280px] gap-6 px-4 sm:px-6 md:grid-cols-3">
            <div className="rounded-[10px] border border-[#2C2D30] bg-[#141518] p-5">
              <Lock className="mb-3 h-5 w-5 text-[#EFC575]" aria-hidden="true" />
              <h3 className="text-sm font-semibold text-[#F5F4EF]">Untrusted code stays static</h3>
              <p className="mt-2 text-xs leading-relaxed text-[#B0B3BC]">
                Analyzed repositories are never executed, installed, or built during ingestion
                or scanning. Archives are bounded against Zip Slip, symlinks, and ratio bombs.
              </p>
            </div>
            <div className="rounded-[10px] border border-[#2C2D30] bg-[#141518] p-5">
              <ShieldCheck className="mb-3 h-5 w-5 text-[#89D8B4]" aria-hidden="true" />
              <h3 className="text-sm font-semibold text-[#F5F4EF]">Tenant isolation &amp; redaction</h3>
              <p className="mt-2 text-xs leading-relaxed text-[#B0B3BC]">
                Workspaces enforce server-side RBAC on every query and export. Secret-like
                literals are redacted before persistence, and workspace API keys are Fernet encrypted.
              </p>
            </div>
            <div className="rounded-[10px] border border-[#2C2D30] bg-[#141518] p-5">
              <FileCode2 className="mb-3 h-5 w-5 text-[#A9CAEF]" aria-hidden="true" />
              <h3 className="text-sm font-semibold text-[#F5F4EF]">Opt-in AI egress only</h3>
              <p className="mt-2 text-xs leading-relaxed text-[#B0B3BC]">
                External LLM calls are disabled by default. Local extractive RAG answers
                repository questions from indexed chunks and verified file citations offline.
              </p>
            </div>
          </div>
        </section>

        {/* Access Terms & FAQ */}
        <section id="faq" className="mx-auto max-w-[1280px] px-4 py-16 sm:px-6">
          <div className="grid gap-10 lg:grid-cols-12">
            <div className="space-y-3 lg:col-span-4">
              <h2 className="text-2xl font-semibold tracking-tight text-[#F5F4EF]">
                Access &amp; FAQ
              </h2>
              <p className="text-xs leading-relaxed text-[#B0B3BC]">
                CODEMIND AI is currently operated as a local engineering intelligence
                platform and B.Sc. Software Engineering research artifact. Cloud deployment
                and public registration remain paused pending owner approval.
              </p>
              <div className="flex items-center gap-2 pt-2 text-xs text-[#89D8B4]">
                <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>No hidden fees or external telemetry in local mode.</span>
              </div>
            </div>
            <div className="divide-y divide-[#2C2D30] rounded-[10px] border border-[#2C2D30] bg-[#141518] lg:col-span-8">
              {FAQS.map((item) => (
                <div key={item.q} className="space-y-1.5 p-5">
                  <h3 className="text-sm font-semibold text-[#F5F4EF]">{item.q}</h3>
                  <p className="text-xs leading-relaxed text-[#B0B3BC]">{item.a}</p>
                </div>
              ))}
            </div>
          </div>
        </section>
      </main>

      {/* Footer closing with full Logo */}
      <footer className="border-t border-[#2C2D30] bg-[#070708] py-12">
        <div className="mx-auto flex max-w-[1280px] flex-col items-start justify-between gap-8 px-4 sm:flex-row sm:items-center sm:px-6">
          <div className="overflow-hidden rounded-[8px] bg-black p-1">
            <BrandImage
              src="/brand/logo.webp"
              alt="CODEMIND AI — Understand. Analyze. Visualize. Secure. Modernize."
              width={220}
              height={147}
              className="block h-auto w-[190px]"
            />
          </div>
          <div className="flex flex-wrap items-center gap-5 text-xs text-[#B0B3BC]">
            <a href="#product" className="hover:text-[#F5F4EF]">Product</a>
            <a href="#languages" className="hover:text-[#F5F4EF]">Languages</a>
            <a href="#privacy" className="hover:text-[#F5F4EF]">Privacy</a>
            <Link href="/login" className="hover:text-[#F5F4EF]">Sign in</Link>
            <Link href="/register" className="hover:text-[#EFC575]">
              {inviteOnly ? "Enter with invite" : "Create account"}
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
