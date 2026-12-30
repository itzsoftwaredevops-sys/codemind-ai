"use client";

import { Code2 } from "lucide-react";
import { ModuleRunPicker } from "@/components/module-run-picker";

export default function ExplorerDirectoryPage(): React.ReactElement {
  return (
    <ModuleRunPicker
      title="Repository Explorer"
      subtitle="Select a repository snapshot to browse indexed directories and source lines"
      icon={<Code2 className="h-5 w-5" />}
      emptyTitle="No indexed repositories yet"
      emptyDescription="Upload a ZIP archive or connect a GitHub repository in a project to explore source files."
      actionLabel="Open Explorer"
      hrefBuilder={({ repositoryId, runId }) => `/repositories/${repositoryId}?run_id=${runId}`}
    />
  );
}
