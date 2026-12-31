"use client";

import { Bot } from "lucide-react";
import { ModuleRunPicker } from "@/components/module-run-picker";

export default function CopilotDirectoryPage(): React.ReactElement {
  return (
    <ModuleRunPicker
      title="AI Copilot"
      subtitle="Select a completed run to ask evidence-grounded repository questions"
      icon={<Bot className="h-5 w-5" />}
      emptyTitle="No indexed repositories for Copilot yet"
      emptyDescription="Analyze a repository to index source chunks and enable grounded local extractive Q&A."
      actionLabel="Open Copilot"
      hrefBuilder={({ runId }) => `/analysis/${runId}/copilot`}
    />
  );
}
