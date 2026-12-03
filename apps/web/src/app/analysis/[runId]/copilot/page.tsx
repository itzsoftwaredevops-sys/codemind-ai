"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  Bot,
  FileCode2,
  Lock,
  MessageSquarePlus,
  Send,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import {
  Badge,
  Button,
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
import { ApiClientError, apiClient } from "@/lib/api";

export default function RunCopilotPage(): React.ReactElement {
  const params = useParams<{ runId: string }>();
  const runId = params.runId;
  const queryClient = useQueryClient();

  const [selectedConvId, setSelectedConvId] = React.useState<string | null>(null);
  const [newTitle, setNewTitle] = React.useState("");
  const [promptText, setPromptText] = React.useState("");
  const [requireExternal, setRequireExternal] = React.useState(false);
  const [errorBanner, setErrorBanner] = React.useState<string | null>(null);

  const runQuery = useQuery({
    queryKey: ["analysis-run", runId],
    queryFn: () => apiClient.getAnalysisRun(runId),
  });

  const run = runQuery.data;
  const projectId = run?.project_id;
  const workspaceId = run?.workspace_id;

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
  const messages = activeConvQuery.data?.messages ?? [];

  return (
    <AppShell
      title="AI Repository Copilot"
      subtitle="LangGraph RAG assistant anchored to indexed code embeddings and verified file/line citations"
      actions={
        <div className="flex flex-wrap items-center gap-2">
          {workspaceId ? (
            <Link href={`/workspaces/${workspaceId}`}>
              <Button variant="outline" size="sm">
                <Lock className="h-3.5 w-3.5" />
                Workspace AI Settings
              </Button>
            </Link>
          ) : null}
          {projectId ? (
            <Link href={`/projects/${projectId}`}>
              <Button variant="outline" size="sm">
                <ArrowLeft className="h-3.5 w-3.5" />
                Back to Project
              </Button>
            </Link>
          ) : null}
        </div>
      }
    >
      <div className="space-y-6">
        {errorBanner ? <StatusNotice tone="error" message={errorBanner} /> : null}

        {aiConfig ? (
          <Card>
            <CardContent className="flex flex-wrap items-center justify-between gap-4 py-4">
              <div className="flex items-center gap-3">
                {aiConfig.allow_code_egress ? (
                  <Sparkles className="h-5 w-5 text-violet-400" />
                ) : (
                  <ShieldCheck className="h-5 w-5 text-emerald-400" />
                )}
                <div>
                  <p className="text-sm font-medium text-slate-100">
                    {aiConfig.allow_code_egress
                      ? `External AI Egress Enabled (${aiConfig.provider} · ${aiConfig.model_name})`
                      : "Privacy-First Local Grounded Mode (Zero External Code Egress)"}
                  </p>
                  <p className="text-xs text-slate-400">
                    {aiConfig.allow_code_egress
                      ? aiConfig.has_api_key
                        ? `Provider credentials configured (${aiConfig.key_hint ?? "active"}). Source snippets are fenced as untrusted data.`
                        : "External egress is enabled, but no provider API key is saved yet — falling back to Local Grounded Mode."
                      : "Workspace opt-in is disabled. Questions are answered deterministically from local code embeddings and static intelligence without external transmission."}
                  </p>
                </div>
              </div>
              <Badge tone={aiConfig.allow_code_egress ? "violet" : "green"}>
                {aiConfig.allow_code_egress ? aiConfig.provider : "LOCAL_EXTRACTIVE"}
              </Badge>
            </CardContent>
          </Card>
        ) : null}

        <div className="grid gap-6 lg:grid-cols-4">
          <Card className="lg:col-span-1">
            <CardHeader>
              <CardTitle className="text-base">Conversations</CardTitle>
              <CardDescription>Scoped to this project and repository run.</CardDescription>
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
                  <MessageSquarePlus className="h-3.5 w-3.5" />
                  New Conversation
                </Button>
              </form>

              <div className="space-y-2">
                {conversations.length === 0 ? (
                  <p className="text-xs text-slate-500">
                    No conversations yet. Ask your first question on the right to start one
                    automatically.
                  </p>
                ) : (
                  conversations.map((conv) => (
                    <button
                      key={conv.id}
                      type="button"
                      onClick={() => setSelectedConvId(conv.id)}
                      className={`w-full rounded-md border p-2.5 text-left text-xs transition-colors ${
                        selectedConvId === conv.id
                          ? "border-blue-500/60 bg-blue-500/10 text-slate-100"
                          : "border-slate-800 bg-slate-950/50 text-slate-300 hover:border-slate-700"
                      }`}
                    >
                      <p className="truncate font-medium">{conv.title}</p>
                      <p className="mt-1 text-[11px] text-slate-500">
                        {conv.message_count} messages
                      </p>
                    </button>
                  ))
                )}
              </div>
            </CardContent>
          </Card>

          <Card className="lg:col-span-3">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <Bot className="h-4 w-4 text-blue-400" />
                {activeConvQuery.data?.conversation.title ?? "Repository Q&A Thread"}
              </CardTitle>
              <CardDescription>
                Every citation is verified against real indexed files and line bounds before
                display.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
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
                      className={`rounded-lg border p-4 ${
                        msg.role === "USER"
                          ? "border-blue-500/30 bg-blue-950/20"
                          : "border-slate-800 bg-slate-950/70"
                      }`}
                    >
                      <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-xs">
                        <div className="flex items-center gap-2">
                          <Badge tone={msg.role === "USER" ? "blue" : "violet"}>{msg.role}</Badge>
                          {msg.role === "ASSISTANT" ? (
                            <span className="font-mono text-[11px] text-slate-400">
                              {msg.provider} · {msg.model}
                            </span>
                          ) : null}
                        </div>
                        {msg.role === "ASSISTANT" ? (
                          <span className="font-mono text-[11px] text-slate-500">
                            tokens: {msg.prompt_tokens} in / {msg.completion_tokens} out
                          </span>
                        ) : null}
                      </div>

                      <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-100">
                        {msg.content}
                      </p>

                      {msg.citations.length > 0 ? (
                        <div className="mt-3 space-y-2 border-t border-slate-800/80 pt-3">
                          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                            Verified Evidence Citations ({msg.citations.length})
                          </p>
                          <div className="grid gap-2 md:grid-cols-2">
                            {msg.citations.map((cite, idx) => (
                              <div
                                key={`${cite.file_path}:${cite.start_line}:${idx}`}
                                className="rounded border border-slate-800 bg-slate-900/70 p-2.5 text-xs"
                              >
                                <div className="flex items-center justify-between gap-2">
                                  <span className="flex items-center gap-1.5 font-mono text-[11px] text-blue-300">
                                    <FileCode2 className="h-3.5 w-3.5 shrink-0" />
                                    {cite.file_path}:{cite.start_line}-{cite.end_line}
                                  </span>
                                  {cite.symbol_name ? (
                                    <Badge tone="neutral">{cite.symbol_name}</Badge>
                                  ) : null}
                                </div>
                                {cite.excerpt ? (
                                  <pre className="mt-2 max-h-24 overflow-auto rounded bg-slate-950 p-2 font-mono text-[11px] text-slate-300">
                                    {cite.excerpt}
                                  </pre>
                                ) : null}
                              </div>
                            ))}
                          </div>
                        </div>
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
                className="space-y-3 border-t border-slate-800 pt-4"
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
                  <label className="flex items-center gap-2 text-xs text-slate-400">
                    <input
                      type="checkbox"
                      checked={requireExternal}
                      onChange={(e) => setRequireExternal(e.target.checked)}
                      className="h-3.5 w-3.5 rounded border-slate-700 bg-slate-900"
                    />
                    Require external LLM provider (rejects if egress is disabled)
                  </label>
                  <Button
                    type="submit"
                    size="sm"
                    disabled={sendMessageMutation.isPending || !projectId || !promptText.trim()}
                  >
                    <Send className="h-3.5 w-3.5" />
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
