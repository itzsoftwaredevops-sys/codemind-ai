"use client";

import { FolderGit2 } from "lucide-react";
import { ModuleRunPicker } from "@/components/module-run-picker";

export default function ProjectsPage(): React.ReactElement {
  return (
    <ModuleRunPicker
      mode="project"
      title="Projects"
      subtitle="Search authorized projects across your workspaces"
      icon={<FolderGit2 className="h-5 w-5" />}
      emptyTitle="No projects found"
      emptyDescription="Open a workspace to create your first project and import a repository."
      actionLabel="Open Project"
      hrefBuilder={({ projectId }) => `/projects/${projectId}`}
    />
  );
}
