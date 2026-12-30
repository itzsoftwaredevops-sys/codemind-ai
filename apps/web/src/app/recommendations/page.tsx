"use client";

import { Wrench } from "lucide-react";
import { ModuleRunPicker } from "@/components/module-run-picker";

export default function RecommendationsDirectoryPage(): React.ReactElement {
  return (
    <ModuleRunPicker
      title="Modernization"
      subtitle="Select a completed run for refactoring, testing gaps, impact, and roadmap"
      icon={<Wrench className="h-5 w-5" />}
      emptyTitle="No recommendations generated yet"
      emptyDescription="Complete a repository analysis to review evidence-backed refactoring and testing guidance."
      actionLabel="Open Recommendations"
      hrefBuilder={({ runId }) => `/analysis/${runId}/recommendations`}
    />
  );
}
