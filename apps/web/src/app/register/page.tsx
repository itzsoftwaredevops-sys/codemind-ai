"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { RegisterInputSchema } from "@codemind/shared";
import { Button, buttonClasses, Input, StatusNotice } from "@codemind/ui";
import { AuthSplitLayout } from "@/components/auth-layout";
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

  const capsQuery = useQuery({
    queryKey: ["public-capabilities"],
    queryFn: () => apiClient.getCapabilities(),
    staleTime: 300_000,
    retry: false,
  });
  const inviteOnly = capsQuery.data?.invite_only_registration === true;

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
    <AuthSplitLayout
      title={inviteOnly ? "Enter with beta invite" : "Create your account"}
      description={
        inviteOnly
          ? "Registration is currently invitation-only. Enter your invite code or pre-approved email."
          : "Registration provisions a personal workspace automatically."
      }
      footer={
        <p className="text-center text-xs text-[#B0B3BC]">
          Already registered?{" "}
          <Link href="/login" className="text-[#EFC575] hover:text-[#F7D794]">
            Sign in
          </Link>
        </p>
      }
    >
      {devToken ? (
        <div className="space-y-4">
          <StatusNotice
            tone="success"
            title="Account created"
            message={`Development verification token: ${devToken}`}
          />
          <div className="flex flex-wrap gap-2">
            <Link
              href={`/verify-email?token=${encodeURIComponent(devToken)}`}
              className={buttonClasses({ variant: "outline", className: "flex-1" })}
            >
              Verify email
            </Link>
            <Button className="flex-1" onClick={() => router.push("/dashboard")}>
              Go to Dashboard
            </Button>
          </div>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4">
          {inviteOnly ? (
            <StatusNotice
              tone="info"
              title="Invitation required"
              message="Public signups are restricted during private beta. Provide your invite code below."
            />
          ) : null}

          {error ? <StatusNotice tone="error" message={error} /> : null}

          <div className="space-y-1.5">
            <label htmlFor="full_name" className="text-xs font-medium text-[#F5F4EF]">
              Full name
            </label>
            <Input
              id="full_name"
              autoComplete="name"
              placeholder="Ada Lovelace"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              required
            />
          </div>

          <div className="space-y-1.5">
            <label htmlFor="email" className="text-xs font-medium text-[#F5F4EF]">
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
            <label htmlFor="password" className="text-xs font-medium text-[#F5F4EF]">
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
            <label htmlFor="invite_code" className="text-xs font-medium text-[#F5F4EF]">
              Invite code{" "}
              <span className="text-[#686B73]">
                {inviteOnly ? "(required unless email is pre-approved)" : "(optional)"}
              </span>
            </label>
            <Input
              id="invite_code"
              type="text"
              autoComplete="off"
              placeholder={inviteOnly ? "Enter beta invite code" : "Optional invite code"}
              value={inviteCode}
              onChange={(e) => setInviteCode(e.target.value)}
            />
          </div>

          <Button type="submit" className="w-full" disabled={submitting}>
            {submitting ? "Creating account..." : "Create account"}
          </Button>
        </form>
      )}
    </AuthSplitLayout>
  );
}
