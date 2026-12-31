"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { LoginInputSchema } from "@codemind/shared";
import { Button, Input, StatusNotice } from "@codemind/ui";
import { AuthSplitLayout } from "@/components/auth-layout";
import { useAuth } from "@/components/providers";
import { ApiClientError, apiClient } from "@/lib/api";

export default function LoginPage(): React.ReactElement {
  const router = useRouter();
  const { setSessionUser } = useAuth();
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const [submitting, setSubmitting] = React.useState(false);

  async function handleSubmit(e: React.FormEvent): Promise<void> {
    e.preventDefault();
    setError(null);

    const parsed = LoginInputSchema.safeParse({ email, password });
    if (!parsed.success) {
      setError(parsed.error.issues[0]?.message ?? "Invalid input");
      return;
    }

    setSubmitting(true);
    try {
      const session = await apiClient.login(parsed.data);
      setSessionUser(session.user, session.access_token);
      router.push("/dashboard");
    } catch (err) {
      if (err instanceof ApiClientError) {
        setError(err.message);
      } else {
        setError("Unable to reach authentication service.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthSplitLayout
      title="Sign in to CODEMIND AI"
      description="Access your engineering workspaces and repository projects."
      footer={
        <p className="text-center text-xs text-[#B0B3BC]">
          New to CODEMIND AI?{" "}
          <Link href="/register" className="text-[#EFC575] hover:text-[#F7D794]">
            Create an account
          </Link>
        </p>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error ? <StatusNotice tone="error" message={error} /> : null}

        <div className="space-y-1.5">
          <label htmlFor="email" className="text-xs font-medium text-[#F5F4EF]">
            Email address
          </label>
          <Input
            id="email"
            type="email"
            autoComplete="email"
            placeholder="developer@company.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </div>

        <div className="space-y-1.5">
          <div className="flex items-center justify-between">
            <label htmlFor="password" className="text-xs font-medium text-[#F5F4EF]">
              Password
            </label>
            <Link
              href="/forgot-password"
              className="text-xs text-[#EFC575] hover:text-[#F7D794]"
            >
              Forgot password?
            </Link>
          </div>
          <Input
            id="password"
            type="password"
            autoComplete="current-password"
            placeholder="Enter your password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </div>

        <Button type="submit" className="w-full" disabled={submitting}>
          {submitting ? "Signing in..." : "Sign in"}
        </Button>
      </form>
    </AuthSplitLayout>
  );
}
