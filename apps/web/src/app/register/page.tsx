"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Code2 } from "lucide-react";
import { RegisterInputSchema } from "@codemind/shared";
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

export default function RegisterPage(): React.ReactElement {
  const router = useRouter();
  const { setSessionUser } = useAuth();
  const [fullName, setFullName] = React.useState("");
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [inviteCode, setInviteCode] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const [devToken, setDevToken] = React.useState<string | null>(null);
  const [submitting, setSubmitting] = React.useState(false);

  async function handleSubmit(e: React.FormEvent): Promise<void> {
    e.preventDefault();
    setError(null);

    const parsed = RegisterInputSchema.safeParse({
      full_name: fullName,
      email,
      password,
      ...(inviteCode.trim() ? { invite_code: inviteCode.trim() } : {}),
    });
    if (!parsed.success) {
      setError(parsed.error.issues[0]?.message ?? "Invalid registration details");
      return;
    }

    setSubmitting(true);
    try {
      const session = await apiClient.register(parsed.data);
      setSessionUser(session.user, session.access_token);
      if (session.dev_verification_token) {
        setDevToken(session.dev_verification_token);
      } else {
        router.push("/dashboard");
      }
    } catch (err) {
      if (err instanceof ApiClientError) {
        setError(err.message);
      } else {
        setError("Unable to reach registration service.");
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
          <CardTitle>Create your account</CardTitle>
          <CardDescription>
            Registration provisions a personal workspace automatically.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {devToken ? (
            <div className="space-y-4">
              <StatusNotice
                tone="success"
                title="Account created"
                message={`Development verification token: ${devToken}`}
              />
              <div className="flex gap-2">
                <Link href={`/verify-email?token=${encodeURIComponent(devToken)}`} className="flex-1">
                  <Button variant="outline" className="w-full">
                    Verify email
                  </Button>
                </Link>
                <Button className="flex-1" onClick={() => router.push("/dashboard")}>
                  Go to Dashboard
                </Button>
              </div>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              {error ? <StatusNotice tone="error" message={error} /> : null}

              <div className="space-y-1.5">
                <label htmlFor="full_name" className="text-xs font-medium text-slate-300">
                  Full name
                </label>
                <Input
                  id="full_name"
                  placeholder="Ada Lovelace"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  required
                />
              </div>

              <div className="space-y-1.5">
                <label htmlFor="email" className="text-xs font-medium text-slate-300">
                  Email address
                </label>
                <Input
                  id="email"
                  type="email"
                  autoComplete="email"
                  placeholder="ada@engineering.dev"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                />
              </div>

              <div className="space-y-1.5">
                <label htmlFor="password" className="text-xs font-medium text-slate-300">
                  Password (minimum 8 characters)
                </label>
                <Input
                  id="password"
                  type="password"
                  autoComplete="new-password"
                  placeholder="Create a strong password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                />
              </div>

              <div className="space-y-1.5">
                <label htmlFor="invite_code" className="text-xs font-medium text-slate-300">
                  Invite code <span className="text-slate-500">(optional / Private Beta)</span>
                </label>
                <Input
                  id="invite_code"
                  type="text"
                  autoComplete="off"
                  placeholder="Enter beta invite code if required"
                  value={inviteCode}
                  onChange={(e) => setInviteCode(e.target.value)}
                />
              </div>

              <Button type="submit" className="w-full" disabled={submitting}>
                {submitting ? "Creating account..." : "Create account"}
              </Button>
            </form>
          )}

          <p className="mt-5 text-center text-xs text-slate-400">
            Already registered?{" "}
            <Link href="/login" className="text-blue-400 hover:text-blue-300">
              Sign in
            </Link>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
