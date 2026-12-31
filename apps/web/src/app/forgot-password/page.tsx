"use client";

import * as React from "react";
import Link from "next/link";
import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { Button, Input, StatusNotice } from "@codemind/ui";
import { AuthSplitLayout } from "@/components/auth-layout";
import { ApiClientError, apiClient } from "@/lib/api";

function ForgotPasswordForm(): React.ReactElement {
  const searchParams = useSearchParams();
  const [email, setEmail] = React.useState("");
  const [token, setToken] = React.useState(searchParams.get("token") ?? "");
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
    <div className="space-y-6">
      {notice ? <StatusNotice tone={notice.tone} message={notice.text} /> : null}

      <form onSubmit={handleRequest} className="space-y-3 border-b border-[#2C2D30] pb-5">
        <label htmlFor="reset-email" className="text-xs font-medium text-[#F5F4EF]">
          1. Account email
        </label>
        <Input
          id="reset-email"
          type="email"
          autoComplete="email"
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
        <label htmlFor="reset-token" className="text-xs font-medium text-[#F5F4EF]">
          2. Reset token &amp; new password
        </label>
        <Input
          id="reset-token"
          placeholder="Paste single-use reset token"
          value={token}
          onChange={(e) => setToken(e.target.value)}
          required
        />
        <Input
          id="new-password"
          type="password"
          autoComplete="new-password"
          placeholder="New password (min 8 chars)"
          value={newPassword}
          onChange={(e) => setNewPassword(e.target.value)}
          minLength={8}
          required
        />
        <Button type="submit" className="w-full" disabled={loading}>
          Reset password
        </Button>
      </form>
    </div>
  );
}

export default function ForgotPasswordPage(): React.ReactElement {
  return (
    <AuthSplitLayout
      title="Reset your password"
      description="Request a single-use reset token and set a new password. Active sessions are revoked on reset."
      footer={
        <p className="text-center text-xs text-[#B0B3BC]">
          <Link href="/login" className="text-[#EFC575] hover:text-[#F7D794]">
            Back to Sign in
          </Link>
        </p>
      }
    >
      <Suspense fallback={<p className="text-xs text-[#B0B3BC]">Loading...</p>}>
        <ForgotPasswordForm />
      </Suspense>
    </AuthSplitLayout>
  );
}
