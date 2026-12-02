"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { Clock } from "lucide-react";
import { Badge, Button, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@codemind/ui";
import { AppShell } from "@/components/app-shell";

const MODULE_PHASE_MAP: Record<string, { title: string; phase: string; description: string }> = {
  explorer: {
    title: "Repository Explorer",
    phase: "Phase 2",
    description: "Safe ZIP extraction, GitHub connector, normalized file tree, and manifest discovery.",
  },
  dependencies: {
    title: "Dependency Intelligence",
    phase: "Phase 3",
    description: "Manifest/lockfile parsing, NetworkX internal dependency graphs, and cycle detection.",
  },
  quality: {
    title: "Code Quality Intelligence",
    phase: "Phase 3",
    description: "Cyclomatic complexity, function metrics, duplication, and maintainability indicators.",
  },
  security: {
    title: "Security & Technical Debt",
    phase: "Phase 4",
    description: "Controlled Semgrep and OSV-Scanner execution with normalized findings and debt register.",
  },
  architecture: {
    title: "Architecture Intelligence",
    phase: "Phase 5",
    description: "Interactive React Flow architecture diagrams backed by extracted AST evidence.",
  },
  api: {
    title: "API Intelligence",
    phase: "Phase 5",
    description: "HTTP endpoint discovery, auth indicators, and OpenAPI/Markdown export.",
  },
  database: {
    title: "Database Intelligence",
    phase: "Phase 5",
    description: "Prisma, SQLAlchemy, and SQL DDL schema extraction with declared vs. inferred ER diagrams.",
  },
  copilot: {
    title: "AI Repository Copilot",
    phase: "Phase 6",
    description: "pgvector RAG and LangGraph Q&A grounded in file and line citations.",
  },
  refactoring: {
    title: "Refactoring & Modernization",
    phase: "Phase 7",
    description: "Evidence-backed refactoring, testing gaps, change impact, and modernization roadmaps.",
  },
  reports: {
    title: "Engineering Reports",
    phase: "Phase 8",
    description: "13-section engineering assessments, commit comparisons, and PDF/Markdown exports.",
  },
};

export default function ModuleRoadmapPlaceholderPage(): React.ReactElement {
  const params = useParams<{ slug: string }>();
  const info = MODULE_PHASE_MAP[params.slug] ?? {
    title: "Analysis Module",
    phase: "Upcoming Phase",
    description: "This module activates in a subsequent development phase.",
  };

  return (
    <AppShell title={info.title} subtitle={`Scheduled for ${info.phase}`}>
      <Card className="max-w-2xl">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Clock className="h-4 w-4 text-blue-400" />
              <CardTitle>{info.title}</CardTitle>
            </div>
            <Badge tone="blue">{info.phase}</Badge>
          </div>
          <CardDescription>{info.description}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4 text-sm text-slate-400">
          <p>
            CODEMIND AI does not display synthetic or hardcoded analysis data. Complete repository
            ingestion and static analysis pipelines will populate this module in {info.phase}.
          </p>
          <Link href="/dashboard">
            <Button variant="outline" size="sm">
              Return to Dashboard
            </Button>
          </Link>
        </CardContent>
      </Card>
    </AppShell>
  );
}
