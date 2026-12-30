"use client";

import { GitBranch } from "lucide-react";
import { ModuleRunPicker } from "@/components/module-run-picker";

export default function ApiIntelligenceDirectoryPage(): React.ReactElement {
  return (
    <ModuleRunPicker
      title="API Intelligence"
      subtitle="Select a completed run to inspect extracted HTTP endpoints and OpenAPI exports"
      icon={<GitBranch className="h-5 w-5" />}
      emptyTitle="No API discoveries yet"
      emptyDescription="Analyze a FastAPI, Flask, Django, Express, NestJS, or Next.js repository to extract routes."
      actionLabel="Inspect APIs"
      hrefBuilder={({ runId }) => `/analysis/${runId}/api`}
    />
  );
}
