"use client";

import { Network } from "lucide-react";
import { ModuleRunPicker } from "@/components/module-run-picker";

export default function DependenciesDirectoryPage(): React.ReactElement {
  return (
    <ModuleRunPicker
      title="Dependencies"
      subtitle="Select a completed run to explore import graphs, cycles, and packages"
      icon={<Network className="h-5 w-5" />}
      emptyTitle="No dependency analyses yet"
      emptyDescription="Run an analysis inside a project to extract manifest packages, cycles, and coupling metrics."
      actionLabel="Inspect Dependencies"
      hrefBuilder={({ runId }) => `/analysis/${runId}/dependencies`}
    />
  );
}
