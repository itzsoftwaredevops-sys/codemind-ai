"use client";

import { Activity } from "lucide-react";
import { ModuleRunPicker } from "@/components/module-run-picker";

export default function QualityDirectoryPage(): React.ReactElement {
  return (
    <ModuleRunPicker
      title="Code Quality"
      subtitle="Select a completed run to review complexity, duplication, and maintainability"
      icon={<Activity className="h-5 w-5" />}
      emptyTitle="No code quality runs yet"
      emptyDescription="Analyze a repository to measure cyclomatic complexity, duplication, and function metrics."
      actionLabel="Inspect Quality"
      hrefBuilder={({ runId }) => `/analysis/${runId}/quality`}
    />
  );
}
