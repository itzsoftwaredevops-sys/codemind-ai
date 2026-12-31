"use client";

import { FileText } from "lucide-react";
import { ModuleRunPicker } from "@/components/module-run-picker";

export default function ReportsDirectoryPage(): React.ReactElement {
  return (
    <ModuleRunPicker
      title="Reports"
      subtitle="Select a completed run to view or export 13-section Web, PDF, and Markdown reports"
      icon={<FileText className="h-5 w-5" />}
      emptyTitle="No assessment reports yet"
      emptyDescription="Analyze a repository to generate structured engineering assessment reports."
      actionLabel="Open Reports"
      hrefBuilder={({ runId }) => `/analysis/${runId}/reports`}
    />
  );
}
