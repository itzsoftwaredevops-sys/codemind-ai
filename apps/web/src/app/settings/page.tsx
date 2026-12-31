"use client";

import * as React from "react";
import Link from "next/link";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Activity, ShieldCheck } from "lucide-react";
import {
  Badge,
  Button,
  buttonClasses,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  StatusNotice,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRow,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { useAuth } from "@/components/providers";
import { ApiClientError, apiClient } from "@/lib/api";

export default function SettingsPage(): React.ReactElement {
  const { user, setSessionUser } = useAuth();
  const [fullName, setFullName] = React.useState(user?.full_name ?? "");
  const [notice, setNotice] = React.useState<{
    tone: "success" | "error";
    text: string;
  } | null>(null);

  React.useEffect(() => {
    if (user) {
      setFullName(user.full_name);
    }
  }, [user]);

  const isSuperAdmin = user?.global_role === "SUPER_ADMIN";

  const readyQuery = useQuery({
    queryKey: ["system-ready"],
    queryFn: () => apiClient.getReadiness(),
    enabled: Boolean(user),
    retry: false,
  });

  const adminJobsQuery = useQuery({
    queryKey: ["admin-jobs"],
    queryFn: () => apiClient.listAdminJobs(),
    enabled: isSuperAdmin,
  });

  const adminLogsQuery = useQuery({
    queryKey: ["admin-audit-logs"],
    queryFn: () => apiClient.listAdminAuditLogs(),
    enabled: isSuperAdmin,
  });

  const updateMutation = useMutation({
    mutationFn: () => apiClient.updateMe({ full_name: fullName }),
    onSuccess: (updated) => {
      setSessionUser(updated);
      setNotice({ tone: "success", text: "Profile updated successfully." });
    },
    onError: (err) => {
      setNotice({
        tone: "error",
        text: err instanceof ApiClientError ? err.message : "Could not update profile.",
      });
    },
  });

  return (
    <AppShell
      title="Profile & Settings"
      subtitle="Account identity, verification status, and platform diagnostics"
    >
      <div className="max-w-4xl space-y-6">
        {notice ? <StatusNotice tone={notice.tone} message={notice.text} /> : null}

        <div className="grid gap-6 md:grid-cols-2">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between gap-2">
                <div>
                  <CardTitle>User Profile</CardTitle>
                  <CardDescription>Manage your account identity details.</CardDescription>
                </div>
                <Badge tone={user?.is_verified ? "success" : "warning"}>
                  {user?.is_verified ? "Verified" : "Unverified"}
                </Badge>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  updateMutation.mutate();
                }}
                className="space-y-4"
              >
                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-[#B0B3BC]">Email address</label>
                  <Input value={user?.email ?? ""} disabled />
                </div>
                <div className="space-y-1.5">
                  <label htmlFor="profile-name" className="text-xs font-medium text-[#F5F4EF]">
                    Full name
                  </label>
                  <Input
                    id="profile-name"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    required
                  />
                </div>
                <div className="flex flex-wrap items-center gap-3">
                  <Button type="submit" disabled={updateMutation.isPending}>
                    {updateMutation.isPending ? "Saving..." : "Save profile"}
                  </Button>
                  {!user?.is_verified ? (
                    <Link
                      href="/verify-email"
                      className={buttonClasses({ variant: "outline", size: "md" })}
                    >
                      Verify Email Token
                    </Link>
                  ) : null}
                </div>
              </form>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Activity className="h-4 w-4 text-[#EFC575]" aria-hidden="true" />
                System Readiness
              </CardTitle>
              <CardDescription>Live status reported by `/api/v1/ready`.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              {readyQuery.isLoading ? (
                <p className="text-[#B0B3BC]">Checking backend readiness...</p>
              ) : readyQuery.data ? (
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-[#B0B3BC]">Overall Status</span>
                    <Badge tone={readyQuery.data.status === "ready" ? "success" : "warning"}>
                      {readyQuery.data.status.toUpperCase()}
                    </Badge>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-[#B0B3BC]">Database</span>
                    <Badge tone={readyQuery.data.checks.database === "ok" ? "success" : "error"}>
                      {readyQuery.data.checks.database}
                    </Badge>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-[#B0B3BC]">Redis Broker</span>
                    <Badge tone="neutral">{readyQuery.data.checks.redis}</Badge>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-[#B0B3BC]">Object Storage</span>
                    <Badge tone={readyQuery.data.checks.storage === "ok" ? "success" : "warning"}>
                      {readyQuery.data.checks.storage}
                    </Badge>
                  </div>
                </div>
              ) : (
                <StatusNotice tone="warning" message="Unable to retrieve readiness probe." />
              )}
              <div className="border-t border-[#2C2D30] pt-3 text-[#B0B3BC]">
                Global role: <span className="font-mono text-[#F5F4EF]">{user?.global_role}</span>
              </div>
            </CardContent>
          </Card>
        </div>

        {isSuperAdmin ? (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <ShieldCheck className="h-4 w-4 text-[#EFC575]" aria-hidden="true" />
                Platform Administration (SUPER_ADMIN)
              </CardTitle>
              <CardDescription>
                Recent background stage executions and global security audit events.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
              <div>
                <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#B0B3BC]">
                  Recent Analysis Jobs ({adminJobsQuery.data?.length ?? 0})
                </h4>
                {(adminJobsQuery.data?.length ?? 0) === 0 ? (
                  <p className="text-xs text-[#686B73]">No jobs recorded.</p>
                ) : (
                  <Table>
                    <TableHead>
                      <TableRow>
                        <TableHeaderCell>Run</TableHeaderCell>
                        <TableHeaderCell>Stage</TableHeaderCell>
                        <TableHeaderCell>Status</TableHeaderCell>
                        <TableHeaderCell>Progress</TableHeaderCell>
                        <TableHeaderCell>Attempts</TableHeaderCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {adminJobsQuery.data?.slice(0, 15).map((j) => (
                        <TableRow key={j.id}>
                          <TableCell className="font-mono">{j.analysis_run_id.slice(0, 8)}</TableCell>
                          <TableCell>{j.stage}</TableCell>
                          <TableCell>
                            <Badge tone={j.status === "COMPLETED" ? "success" : j.status === "FAILED" ? "error" : "info"}>
                              {j.status}
                            </Badge>
                          </TableCell>
                          <TableCell className="tabular-nums">{j.progress_pct}%</TableCell>
                          <TableCell className="tabular-nums">{j.attempts}</TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                )}
              </div>

              <div>
                <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#B0B3BC]">
                  Global Audit Events ({adminLogsQuery.data?.length ?? 0})
                </h4>
                <div className="max-h-64 divide-y divide-[#2C2D30] overflow-y-auto rounded-[8px] border border-[#2C2D30]">
                  {(adminLogsQuery.data ?? []).slice(0, 20).map((ev) => (
                    <div key={ev.id} className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 text-xs">
                      <span className="font-mono text-[#EFC575]">{ev.action}</span>
                      <span className="text-[#686B73] tabular-nums">
                        {new Date(ev.created_at).toLocaleString()}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </CardContent>
          </Card>
        ) : null}
      </div>
    </AppShell>
  );
}
