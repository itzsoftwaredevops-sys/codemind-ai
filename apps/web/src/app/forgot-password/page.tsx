"use client";

import * as React from "react";
import Link from "next/link";
import {
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  StatusNotice,
} from "@codemind/ui";
import { ApiClientError, apiClient } from "@/lib/api";

export default function ForgotPasswordPage(): React.ReactElement {
  const [email, setEmail] = React.useState("");
  const [token, setToken] = React.useState("");
  const [newPassword, setNewPassword] = React.useState("");
  const [notice, setNotice] = React.useState<{
    tone: "info" | "success" | "error";
    text: string;
  } | null>(null);
  const [loading, setLoading] = React.useState(false);

  async function handleRequest(e: React.FormEvent): Promise<void> {
    e.preventDefault();
    setNotice(null);
    setLoading(true);
    try {
      const res = await apiClient.requestPasswordReset(email);
      if (res.dev_token) {
        setToken(res.dev_token);
        setNotice({
          tone: "info",
          text: `${res.message} Development reset token prefilled below.`,
        });
      } else {
        setNotice({ tone: "info", text: res.message });
      }
    } catch (err) {
      setNotice({
        tone: "error",
        text: err instanceof ApiClientError ? err.message : "Reset request failed.",
      });
    } finally {
      setLoading(false);
    }
  }

  async function handleConfirm(e: React.FormEvent): Promise<void> {
    e.preventDefault();
    setNotice(null);
    setLoading(true);
    try {
      const res = await apiClient.confirmPasswordReset({
        token: token.trim(),
        new_password: newPassword,
      });
      setNotice({ tone: "success", text: res.message });
    } catch (err) {
      setNotice({
        tone: "error",
        text: err instanceof ApiClientError ? err.message : "Password reset failed.",
      });
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#060b16] px-4 py-12">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle>Reset your password</CardTitle>
          <CardDescription>
            Request a reset token and set a new password. All existing sessions will be revoked.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          {notice ? <StatusNotice tone={notice.tone} message={notice.text} /> : null}

          <form onSubmit={handleRequest} className="space-y-3 border-b border-slate-800 pb-5">
            <label htmlFor="reset-email" className="text-xs font-medium text-slate-300">
              1. Account email
            </label>
            <Input
              id="reset-email"
              type="email"
              placeholder="developer@company.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
            <Button type="submit" variant="secondary" className="w-full" disabled={loading}>
              Request reset token
            </Button>
          </form>

          <form onSubmit={handleConfirm} className="space-y-3">
            <label htmlFor="reset-token" className="text-xs font-medium text-slate-300">
              2. Reset token &amp; new password
            </label>
            <Input
              id="reset-token"
              placeholder="Paste reset token"
              value={token}
              onChange={(e) => setToken(e.target.value)}
              required
            />
            <Input
              type="password"
              placeholder="New password (min 8 chars)"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              required
            />
            <Button type="submit" className="w-full" disabled={loading}>
              Reset password
            </Button>
          </form>

          <p className="text-center text-xs text-slate-400">
            <Link href="/login" className="text-blue-400 hover:text-blue-300">
              Back to Sign in
            </Link>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
