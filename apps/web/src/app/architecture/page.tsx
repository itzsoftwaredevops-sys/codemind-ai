"use client";

import { Boxes } from "lucide-react";
import { ModuleRunPicker } from "@/components/module-run-picker";

export default function ArchitectureDirectoryPage(): React.ReactElement {
  return (
    <ModuleRunPicker
      title="Architecture"
      subtitle="Select a completed analysis run to inspect the module & layer map"
      icon={<Boxes className="h-5 w-5" />}
      emptyTitle="No completed architecture analyses yet"
      emptyDescription="Upload or connect a repository in a project to extract layered architecture nodes and dependencies."
      actionLabel="Open Map"
      hrefBuilder={({ runId }) => `/analysis/${runId}/architecture`}
    />
  );
}
