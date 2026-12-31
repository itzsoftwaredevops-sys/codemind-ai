"use client";

import { ListChecks } from "lucide-react";
import { ModuleRunPicker } from "@/components/module-run-picker";

export default function TechnicalDebtDirectoryPage(): React.ReactElement {
  return (
    <ModuleRunPicker
      title="Technical Debt"
      subtitle="Select a completed run to prioritize maintenance debt and effort ranges"
      icon={<ListChecks className="h-5 w-5" />}
      emptyTitle="No technical debt registers yet"
      emptyDescription="Analyze a repository to generate prioritized maintenance items with heuristic effort ranges."
      actionLabel="Inspect Debt"
      hrefBuilder={({ runId }) => `/analysis/${runId}/technical-debt`}
    />
  );
}
