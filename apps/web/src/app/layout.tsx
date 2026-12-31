import type { Metadata } from "next";
import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/700.css";
import "@fontsource/jetbrains-mono/400.css";
import "@fontsource/jetbrains-mono/500.css";
import "@fontsource/jetbrains-mono/600.css";
import "./globals.css";
import { Providers } from "@/components/providers";

export const metadata: Metadata = {
  metadataBase: new URL(process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000"),
  title: {
    default: "CODEMIND AI — See what your code depends on",
    template: "%s · CODEMIND AI",
  },
  description:
    "Map an unfamiliar repository, trace changes across modules and check each recommendation against the source. Understand. Analyze. Visualize. Secure. Modernize.",
  icons: {
    icon: [
      { url: "/favicon.ico", sizes: "any" },
      { url: "/brand/icon-16.png", type: "image/png", sizes: "16x16" },
      { url: "/brand/icon-32.png", type: "image/png", sizes: "32x32" },
      { url: "/brand/icon-48.png", type: "image/png", sizes: "48x48" },
    ],
    apple: [{ url: "/brand/apple-touch-icon.png", sizes: "180x180" }],
  },
  openGraph: {
    title: "CODEMIND AI — Software Engineering Intelligence Platform",
    description:
      "Map an unfamiliar repository, trace changes across modules and check each recommendation against the source.",
    images: [
      {
        url: "/brand/cover-banner.webp",
        width: 1080,
        height: 602,
        alt: "CODEMIND AI workflow banner from repository import through modernization recommendations",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "CODEMIND AI — See what your code depends on",
    description:
      "Deterministic static analysis, architecture mapping, security review and evidence-grounded AI reasoning.",
    images: ["/brand/cover-banner.webp"],
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>): React.ReactElement {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-[#0C0D0F] font-sans text-[#F5F4EF] antialiased">
        <a
          href="#main-content"
          className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[100] focus:rounded-[7px] focus:bg-[#EFC575] focus:px-3 focus:py-2 focus:text-xs focus:font-semibold focus:text-[#201A0D]"
        >
          Skip to main content
        </a>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
