import type { Metadata } from "next";
import "./globals.css";
import { Providers } from "@/components/providers";

export const metadata: Metadata = {
  title: "CODEMIND AI — Software Engineering Intelligence Platform",
  description:
    "Understand. Analyze. Visualize. Secure. Modernize. Deterministic repository analysis and evidence-grounded AI engineering intelligence.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>): React.ReactElement {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-[#060b16] text-slate-100 antialiased">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
