"use client";

import * as React from "react";
import Link from "next/link";
import { useMutation } from "@tanstack/react-query";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  StatusNotice,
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
    <AppShell title="Profile & Settings" subtitle="Identity, verification status, and preferences">
      <div className="max-w-2xl space-y-6">
        {notice ? <StatusNotice tone={notice.tone} message={notice.text} /> : null}

        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle>User Profile</CardTitle>
                <CardDescription>Manage your account identity details.</CardDescription>
              </div>
              <Badge tone={user?.is_verified ? "green" : "amber"}>
                {user?.is_verified ? "Email Verified" : "Unverified"}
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
                <label className="text-xs font-medium text-slate-300">Email address</label>
                <Input value={user?.email ?? ""} disabled />
              </div>
              <div className="space-y-1.5">
                <label htmlFor="profile-name" className="text-xs font-medium text-slate-300">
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
                  <Link href="/verify-email">
                    <Button variant="outline">Verify Email Token</Button>
                  </Link>
                ) : null}
              </div>
            </form>
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
}
