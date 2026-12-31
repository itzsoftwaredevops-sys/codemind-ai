import * as React from "react";
import Link from "next/link";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@codemind/ui";
import { BrandImage } from "@/components/brand-image";

export function AuthSplitLayout({
  title,
  description,
  children,
  footer,
}: {
  title: string;
  description: string;
  children: React.ReactNode;
  footer?: React.ReactNode | undefined;
}): React.ReactElement {
  return (
    <div className="grid min-h-screen bg-[#0C0D0F] text-[#F5F4EF] lg:grid-cols-12">
      {/* Left Brand Stage */}
      <aside className="hidden flex-col justify-between border-r border-[#2C2D30] bg-black p-12 lg:col-span-5 lg:flex">
        <Link href="/" className="inline-flex items-center gap-2.5 text-sm font-semibold text-[#F5F4EF]">
          <span className="flex h-8 w-8 items-center justify-center overflow-hidden rounded-[6px] bg-black">
            <BrandImage src="/brand/icon.webp" alt="" width={32} height={32} priority className="h-8 w-8 object-contain" />
          </span>
          <span>CODEMIND AI</span>
        </Link>

        <div className="mx-auto w-full max-w-sm space-y-6">
          <div className="overflow-hidden rounded-[12px] bg-black p-2">
            <BrandImage
              src="/brand/logo.webp"
              alt="CODEMIND AI — Understand. Analyze. Visualize. Secure. Modernize."
              width={1080}
              height={720}
              priority
              className="block h-auto w-full"
            />
          </div>
          <p className="text-center text-xs leading-relaxed text-[#B0B3BC]">
            Deterministic repository analysis, architecture mapping, security review,
            and evidence-grounded engineering intelligence.
          </p>
        </div>

        <p className="text-center font-mono text-[11px] text-[#686B73]">
          Static-only analysis · Tenant isolated
        </p>
      </aside>

      {/* Right Focused Form Stage */}
      <main id="main-content" className="flex flex-col items-center justify-center px-4 py-12 sm:px-8 lg:col-span-7">
        <Link href="/" className="mb-8 inline-flex items-center gap-2.5 lg:hidden">
          <span className="flex h-8 w-8 items-center justify-center overflow-hidden rounded-[6px] bg-black">
            <BrandImage src="/brand/icon.webp" alt="" width={32} height={32} priority className="h-8 w-8 object-contain" />
          </span>
          <span className="text-sm font-semibold tracking-tight text-[#F5F4EF]">
            CODEMIND AI
          </span>
        </Link>

        <Card className="w-full max-w-[440px]">
          <CardHeader className="space-y-1.5">
            <CardTitle className="text-xl">{title}</CardTitle>
            <CardDescription>{description}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {children}
            {footer ? <div className="pt-2">{footer}</div> : null}
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
