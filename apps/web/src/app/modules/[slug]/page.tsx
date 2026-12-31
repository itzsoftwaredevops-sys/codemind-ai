"use client";

import * as React from "react";
import Link from "next/link";
import { notFound, useParams, useRouter } from "next/navigation";
import { AppShell } from "@/components/app-shell";

const LEGACY_SLUG_REDIRECTS: Record<string, string> = {
  explorer: "/explorer",
  dependencies: "/dependencies",
  quality: "/quality",
  security: "/security",
  "technical-debt": "/technical-debt",
  debt: "/technical-debt",
  architecture: "/architecture",
  api: "/api-intelligence",
  "api-intelligence": "/api-intelligence",
  database: "/database-schema",
  "database-schema": "/database-schema",
  copilot: "/copilot",
  refactoring: "/recommendations",
  recommendations: "/recommendations",
  reports: "/reports",
};

export default function LegacyModuleRedirectPage(): React.ReactElement {
  const params = useParams<{ slug: string }>();
  const router = useRouter();
  const slug = String(params.slug ?? "").toLowerCase();
  const target = LEGACY_SLUG_REDIRECTS[slug];

  React.useEffect(() => {
    if (target) {
      router.replace(target);
    }
  }, [target, router]);

  if (!target) {
    notFound();
  }

  return (
    <AppShell title="Redirecting..." subtitle={`Opening ${target}`}>
      <p className="text-xs text-[#B0B3BC]">
        Redirecting bookmark to{" "}
        <Link href={target} className="text-[#EFC575] underline">
          {target}
        </Link>
        ...
      </p>
    </AppShell>
  );
}
