"use client";

import * as React from "react";
import Link from "next/link";
import { Suspense } from "react";
import { useParams, useSearchParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  Bot,
  Lock,
  MessageSquarePlus,
  Send,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import {
  Badge,
  Button,
  buttonClasses,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
  Input,
  StatusNotice,
  Textarea,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { CodeEvidenceLink } from "@/components/code-evidence-link";
import { ApiClientError, apiClient } from "@/lib/api";

function CopilotInner(): React.ReactElement {
  const params = useParams<{ runId: string }>();
  const searchParams = useSearchParams();
  const runId = params.runId;
  const queryClient = useQueryClient();

  const [selectedConvId, setSelectedConvId] = React.useState<string | null>(null);
  const [newTitle, setNewTitle] = React.useState("");
  const [promptText, setPromptText] = React.useState(searchParams.get("prompt") ?? "");
  const [requireExternal, setRequireExternal] = React.useState(false);
  const [errorBanner, setErrorBanner] = React.useState<string | null>(null);

  const runQuery = useQuery({
    queryKey: ["analysis-run", runId],
    queryFn: () => apiClient.getAnalysisRun(runId),
  });

  const run = runQuery.data;
  const projectId = run?.project_id;
  const workspaceId = run?.workspace_id;
  const repoId = run?.repository_id;
  const currentPath = `/analysis/${runId}/copilot`;

  const aiConfigQuery = useQuery({
    queryKey: ["workspace-ai-config", workspaceId],
    queryFn: () => apiClient.getWorkspaceAiConfig(workspaceId!),
    enabled: Boolean(workspaceId),
  });

  const conversationsQuery = useQuery({
    queryKey: ["project-conversations", projectId],
    queryFn: () => apiClient.listProjectConversations(projectId!),
    enabled: Boolean(projectId),
  });

  const conversations = React.useMemo(
    () => conversationsQuery.data ?? [],
    [conversationsQuery.data]
  );

  React.useEffect(() => {
    if (!selectedConvId && conversations.length > 0) {
      setSelectedConvId(conversations[0]!.id);
    }
  }, [conversations, selectedConvId]);

  const activeConvQuery = useQuery({
    queryKey: ["conversation-detail", selectedConvId],
    queryFn: () => apiClient.getConversation(selectedConvId!),
    enabled: Boolean(selectedConvId),
  });

  const createConvMutation = useMutation({
    mutationFn: (title?: string | undefined) =>
      apiClient.createProjectConversation(projectId!, {
        title: title?.trim() || undefined,
        analysis_run_id: runId,
      }),
    onSuccess: (created) => {
      setNewTitle("");
      setSelectedConvId(created.id);
      setErrorBanner(null);
      void queryClient.invalidateQueries({ queryKey: ["project-conversations", projectId] });
    },
    onError: (err) => {
      setErrorBanner(
        err instanceof ApiClientError ? err.message : "Could not start conversation."
      );
    },
  });

  const sendMessageMutation = useMutation({
    mutationFn: async (payload: { content: string; require_external_llm: boolean }) => {
      let targetConvId = selectedConvId;
      if (!targetConvId && projectId) {
        const created = await apiClient.createProjectConversation(projectId, {
          title: payload.content.slice(0, 60),
          analysis_run_id: runId,
        });
        targetConvId = created.id;
        setSelectedConvId(created.id);
        void queryClient.invalidateQueries({ queryKey: ["project-conversations", projectId] });
      }
      if (!targetConvId) {
        throw new Error("No conversation selected.");
      }
      return apiClient.postConversationMessage(targetConvId, {
        content: payload.content,
        analysis_run_id: runId,
        require_external_llm: payload.require_external_llm,
      });
    },
    onSuccess: () => {
      setPromptText("");
      setErrorBanner(null);
      void queryClient.invalidateQueries({ queryKey: ["conversation-detail", selectedConvId] });
      void queryClient.invalidateQueries({ queryKey: ["project-conversations", projectId] });
    },
    onError: (err) => {
      setErrorBanner(err instanceof ApiClientError ? err.message : "Copilot query failed.");
    },
  });

  const aiConfig = aiConfigQuery.data ?? activeConvQuery.data?.ai_config;
  const externalReady = Boolean(
    aiConfig?.allow_code_egress && aiConfig?.has_api_key && aiConfig?.is_enabled
  );
  const messages = activeConvQuery.data?.messages ?? [];

  return (
    <AppShell
      title="AI Repository Copilot"
      subtitle={`Run ${runId.slice(0, 8)} · Grounded Q&A anchored to indexed code embeddings and verified file citations`}
      breadcrumbs={[
        { label: "AI Copilot", href: "/copilot" },
        { label: `Run ${runId.slice(0, 8)}` },
      ]}
      actions={
        <div className="flex flex-wrap items-center gap-2">
          {workspaceId ? (
            <Link
              href={`/workspaces/${workspaceId}`}
              className={buttonClasses({ variant: "outline", size: "sm" })}
            >
              <Lock className="h-3.5 w-3.5" aria-hidden="true" />
              Workspace AI Settings
            </Link>
          ) : null}
          {projectId ? (
            <Link
              href={`/projects/${projectId}`}
              className={buttonClasses({ variant: "outline", size: "sm" })}
            >
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Back to Project
            </Link>
          ) : null}
        </div>
      }
    >
      <div className="space-y-5">
        {errorBanner ? <StatusNotice tone="error" message={errorBanner} /> : null}

        {aiConfig ? (
          <Card>
            <CardContent className="flex flex-wrap items-center justify-between gap-4 py-3.5">
              <div className="flex items-center gap-3">
                {externalReady ? (
                  <Sparkles className="h-4 w-4 text-[#EFC575]" aria-hidden="true" />
                ) : (
                  <ShieldCheck className="h-4 w-4 text-[#89D8B4]" aria-hidden="true" />
                )}
                <div>
                  <p className="text-xs font-semibold text-[#F5F4EF]">
                    {externalReady
                      ? `External AI Egress Enabled (${aiConfig.provider} · ${aiConfig.model_name})`
                      : "Privacy-First Local Grounded Mode (Zero External Code Egress)"}
                  </p>
                  <p className="text-[11px] text-[#B0B3BC]">
                    {externalReady
                      ? `Provider credentials configured (${aiConfig.key_hint ?? "active"}). Snippets fenced as untrusted data.`
                      : !aiConfig.allow_code_egress
                        ? "Workspace opt-in is off. Answers derive deterministically from local embeddings and static facts."
                        : !aiConfig.is_enabled
                          ? "External provider is disabled in workspace settings — using Local Grounded Mode."
                          : "External egress enabled without saved key — falling back to Local Grounded Mode."}
                  </p>
                </div>
              </div>
              <Badge tone={externalReady ? "warning" : "success"}>
                {externalReady ? aiConfig.provider : "LOCAL_EXTRACTIVE"}
              </Badge>
            </CardContent>
          </Card>
        ) : null}

        <div className="grid gap-5 lg:grid-cols-4">
          <Card className="lg:col-span-1">
            <CardHeader className="pb-3">
              <CardTitle className="text-sm">Conversations</CardTitle>
              <CardDescription className="text-xs">Scoped to this project.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  if (projectId) createConvMutation.mutate(newTitle);
                }}
                className="space-y-2"
              >
                <Input
                  placeholder="New thread title..."
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  disabled={!projectId || createConvMutation.isPending}
                />
                <Button
                  type="submit"
                  size="sm"
                  variant="secondary"
                  className="w-full"
                  disabled={!projectId || createConvMutation.isPending}
                >
                  <MessageSquarePlus className="h-3.5 w-3.5" aria-hidden="true" />
                  New Conversation
                </Button>
              </form>

              <div className="space-y-2">
                {conversations.length === 0 ? (
                  <p className="text-xs text-[#686B73]">
                    No conversations yet. Ask your first question on the right.
                  </p>
                ) : (
                  conversations.map((conv) => (
                    <button
                      key={conv.id}
                      type="button"
                      onClick={() => setSelectedConvId(conv.id)}
                      className={`w-full rounded-[7px] border p-2.5 text-left text-xs transition-colors ${
                        selectedConvId === conv.id
                          ? "border-[#EFC575] bg-[#28231A] text-[#F5F4EF]"
                          : "border-[#2C2D30] bg-[#0C0D0F] text-[#B0B3BC] hover:border-[#686B73]"
                      }`}
                    >
                      <p className="truncate font-medium">{conv.title}</p>
                      <p className="mt-1 text-[11px] text-[#686B73] tabular-nums">
                        {conv.message_count} messages
                      </p>
                    </button>
                  ))
                )}
              </div>
            </CardContent>
          </Card>

          <Card className="lg:col-span-3">
            <CardHeader className="border-b border-[#2C2D30] pb-3.5">
              <CardTitle className="flex items-center gap-2 text-sm">
                <Bot className="h-4 w-4 text-[#EFC575]" aria-hidden="true" />
                {activeConvQuery.data?.conversation.title ?? "Repository Q&A Thread"}
              </CardTitle>
              <CardDescription className="text-xs">
                Every citation is checked against indexed repository files and line bounds before display.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4 pt-4">
              <div className="max-h-[480px] space-y-4 overflow-y-auto pr-1">
                {messages.length === 0 ? (
                  <EmptyState
                    icon={<Bot className="h-5 w-5" />}
                    title="Ask about architecture, routes, security, or functions"
                    description="Try asking: 'Which endpoints handle authentication and how are database models defined?'"
                  />
                ) : (
                  messages.map((msg) => (
                    <div
                      key={msg.id}
                      className={`rounded-[9px] border p-4 ${
                        msg.role === "USER"
                          ? "border-[#EFC575]/35 bg-[#28231A]/45"
                          : "border-[#2C2D30] bg-[#0C0D0F]"
                      }`}
                    >
                      <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-xs">
                        <div className="flex items-center gap-2">
                          <Badge tone={msg.role === "USER" ? "gold" : "info"}>
                            {msg.role}
                          </Badge>
                          {msg.role === "ASSISTANT" ? (
                            <>
                              <Badge
                                tone={msg.provider === "LOCAL_EXTRACTIVE" ? "success" : "warning"}
                              >
                                {msg.provider === "LOCAL_EXTRACTIVE"
                                  ? "Local Extractive (No LLM)"
                                  : "External LLM"}
                              </Badge>
                              <span className="font-mono text-[11px] text-[#B0B3BC]">
                                {msg.provider} · {msg.model}
                              </span>
                            </>
                          ) : null}
                        </div>
                        {msg.role === "ASSISTANT" ? (
                          <span className="font-mono text-[11px] text-[#686B73] tabular-nums">
                            tokens: {msg.prompt_tokens} in / {msg.completion_tokens} out
                          </span>
                        ) : null}
                      </div>

                      <p className="whitespace-pre-wrap text-sm leading-relaxed text-[#F5F4EF]">
                        {msg.content}
                      </p>

                      {msg.citations.length > 0 ? (
                        <div className="mt-3 space-y-2 border-t border-[#2C2D30] pt-3">
                          <p className="text-[11px] font-semibold uppercase tracking-wider text-[#B0B3BC]">
                            Verified Evidence Citations ({msg.citations.length})
                          </p>
                          <div className="grid gap-2 md:grid-cols-2">
                            {msg.citations.map((cite, idx) => (
                              <div
                                key={`${cite.file_path}:${cite.start_line}:${idx}`}
                                className="space-y-1.5 rounded-[7px] border border-[#2C2D30] bg-[#141518] p-2.5 text-xs"
                              >
                                <div className="flex flex-wrap items-center justify-between gap-2">
                                  <CodeEvidenceLink
                                    repositoryId={repoId}
                                    runId={runId}
                                    filePath={cite.file_path}
                                    startLine={cite.start_line}
                                    endLine={cite.end_line}
                                    fromPath={currentPath}
                                  />
                                  {cite.symbol_name ? (
                                    <Badge tone="neutral">{cite.symbol_name}</Badge>
                                  ) : null}
                                </div>
                                {cite.excerpt ? (
                                  <pre className="max-h-24 overflow-auto rounded-[5px] border border-[#2C2D30] bg-[#070708] p-2 font-mono text-[11px] text-[#D7D8DC]">
                                    {cite.excerpt}
                                  </pre>
                                ) : null}
                              </div>
                            ))}
                          </div>
                        </div>
                      ) : msg.role === "ASSISTANT" ? (
                        <p className="mt-3 border-t border-[#2C2D30] pt-2.5 text-[11px] text-[#8A8D96]">
                          No verified source citations matched this response.
                        </p>
                      ) : null}
                    </div>
                  ))
                )}
              </div>

              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  if (!promptText.trim()) return;
                  sendMessageMutation.mutate({
                    content: promptText,
                    require_external_llm: requireExternal,
                  });
                }}
                className="space-y-3 border-t border-[#2C2D30] pt-4"
              >
                <Textarea
                  rows={3}
                  placeholder="Ask a question grounded in this repository's files, routes, schema, or security findings..."
                  value={promptText}
                  onChange={(e) => setPromptText(e.target.value)}
                  disabled={sendMessageMutation.isPending || !projectId}
                  required
                />
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <label className="flex items-center gap-2 text-xs text-[#B0B3BC]">
                    <input
                      type="checkbox"
                      checked={requireExternal}
                      onChange={(e) => setRequireExternal(e.target.checked)}
                      className="h-3.5 w-3.5 accent-[#EFC575]"
                    />
                    Require external LLM provider (rejects if egress is disabled)
                  </label>
                  <Button
                    type="submit"
                    size="sm"
                    disabled={sendMessageMutation.isPending || !projectId || !promptText.trim()}
                  >
                    <Send className="h-3.5 w-3.5" aria-hidden="true" />
                    {sendMessageMutation.isPending ? "Analyzing..." : "Ask Copilot"}
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        </div>
      </div>
    </AppShell>
  );
}

export default function RunCopilotPage(): React.ReactElement {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#0C0D0F]" />}>
      <CopilotInner />
    </Suspense>
  );
}
