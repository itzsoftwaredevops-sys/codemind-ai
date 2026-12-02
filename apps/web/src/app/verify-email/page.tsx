"use client";

import * as React from "react";
import Link from "next/link";
import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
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
    <Card className="w-full max-w-md">
      <CardHeader>
        <CardTitle>Verify your email address</CardTitle>
        <CardDescription>
          Paste your single-use email verification token below.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-4">
          {status ? <StatusNotice tone={status.tone} message={status.text} /> : null}
          <Input
            placeholder="Verification token"
            value={token}
            onChange={(e) => setToken(e.target.value)}
            required
          />
          <Button type="submit" className="w-full" disabled={submitting}>
            {submitting ? "Verifying..." : "Confirm email verification"}
          </Button>
        </form>
        <div className="mt-4 text-center text-xs text-slate-400">
          <Link href="/dashboard" className="text-blue-400 hover:text-blue-300">
            Return to Dashboard
          </Link>
        </div>
      </CardContent>
    </Card>
  );
}

export default function VerifyEmailPage(): React.ReactElement {
  return (
    <div className="flex min-h-screen items-center justify-center bg-[#060b16] px-4 py-12">
      <Suspense fallback={<div className="text-sm text-slate-400">Loading...</div>}>
        <VerifyEmailForm />
      </Suspense>
    </div>
  );
}
