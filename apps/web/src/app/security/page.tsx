"use client";

import { ShieldAlert } from "lucide-react";
import { ModuleRunPicker } from "@/components/module-run-picker";

export default function SecurityDirectoryPage(): React.ReactElement {
  return (
    <ModuleRunPicker
      title="Security"
      subtitle="Select a completed run to review scanner coverage, findings, and triage"
      icon={<ShieldAlert className="h-5 w-5" />}
      emptyTitle="No security scans yet"
      emptyDescription="Run repository analysis to inspect native rule checks, scanner coverage, and redacted findings."
      actionLabel="Inspect Security"
      hrefBuilder={({ runId }) => `/analysis/${runId}/security`}
    />
  );
}
