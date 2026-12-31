"use client";

import { Database } from "lucide-react";
import { ModuleRunPicker } from "@/components/module-run-picker";

export default function DatabaseSchemaDirectoryPage(): React.ReactElement {
  return (
    <ModuleRunPicker
      title="Database Schema"
      subtitle="Select a completed run to explore ER diagrams and declared vs. inferred links"
      icon={<Database className="h-5 w-5" />}
      emptyTitle="No database schemas yet"
      emptyDescription="Analyze a repository containing SQLAlchemy, Prisma, or SQL DDL files to build an ER diagram."
      actionLabel="Inspect Schema"
      hrefBuilder={({ runId }) => `/analysis/${runId}/database`}
    />
  );
}
