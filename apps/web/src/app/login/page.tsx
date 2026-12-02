"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Code2 } from "lucide-react";
import { LoginInputSchema } from "@codemind/shared";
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
    <div className="flex min-h-screen flex-col items-center justify-center bg-[#060b16] px-4 py-12">
      <Link href="/" className="mb-6 flex items-center gap-2 text-slate-100">
        <div className="flex h-8 w-8 items-center justify-center rounded-md border border-blue-500/40 bg-blue-600/20 text-blue-400">
          <Code2 className="h-4 w-4" />
        </div>
        <span className="text-base font-semibold tracking-tight">CODEMIND AI</span>
      </Link>

      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle>Sign in to CODEMIND AI</CardTitle>
          <CardDescription>
            Access your engineering workspaces and repository projects.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            {error ? <StatusNotice tone="error" message={error} /> : null}

            <div className="space-y-1.5">
              <label htmlFor="email" className="text-xs font-medium text-slate-300">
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
                <label htmlFor="password" className="text-xs font-medium text-slate-300">
                  Password
                </label>
                <Link
                  href="/forgot-password"
                  className="text-xs text-blue-400 hover:text-blue-300"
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

          <p className="mt-5 text-center text-xs text-slate-400">
            New to CODEMIND AI?{" "}
            <Link href="/register" className="text-blue-400 hover:text-blue-300">
              Create an account
            </Link>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
