"use client";

import * as React from "react";
import Link from "next/link";
import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { Button, Input, StatusNotice } from "@codemind/ui";
import { AuthSplitLayout } from "@/components/auth-layout";
import { ApiClientError, apiClient } from "@/lib/api";

function VerifyEmailForm(): React.ReactElement {
  const searchParams = useSearchParams();
  const [token, setToken] = React.useState(searchParams.get("token") ?? "");
  const [status, setStatus] = React.useState<{ tone: "success" | "error"; text: string } | null>(
    null
  );
  const [submitting, setSubmitting] = React.useState(false);

  async function handleSubmit(e: React.FormEvent): Promise<void> {
    e.preventDefault();
    setStatus(null);
    setSubmitting(true);
    try {
      const res = await apiClient.verifyEmail(token.trim());
      setStatus({ tone: "success", text: res.message });
    } catch (err) {
      setStatus({
        tone: "error",
        text: err instanceof ApiClientError ? err.message : "Verification failed.",
      });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {status ? <StatusNotice tone={status.tone} message={status.text} /> : null}
      <div className="space-y-1.5">
        <label htmlFor="verify-token" className="text-xs font-medium text-[#F5F4EF]">
          Verification token
        </label>
        <Input
          id="verify-token"
          placeholder="Verification token"
          value={token}
          onChange={(e) => setToken(e.target.value)}
          required
        />
      </div>
      <Button type="submit" className="w-full" disabled={submitting}>
        {submitting ? "Verifying..." : "Confirm email verification"}
      </Button>
    </form>
  );
}

export default function VerifyEmailPage(): React.ReactElement {
  return (
    <AuthSplitLayout
      title="Verify your email address"
      description="Paste your single-use email verification token below."
      footer={
        <p className="text-center text-xs text-[#B0B3BC]">
          <Link href="/dashboard" className="text-[#EFC575] hover:text-[#F7D794]">
            Return to Dashboard
          </Link>
        </p>
      }
    >
      <Suspense fallback={<p className="text-xs text-[#B0B3BC]">Loading...</p>}>
        <VerifyEmailForm />
      </Suspense>
    </AuthSplitLayout>
  );
}
