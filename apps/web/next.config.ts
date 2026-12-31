import path from "node:path";
import type { NextConfig } from "next";

const enableStandalone =
  process.env.NEXT_OUTPUT_STANDALONE === "true" ||
  Boolean(process.env.FIREBASE_APP_HOSTING);

const nextConfig: NextConfig = {
  ...(enableStandalone ? { output: "standalone" as const } : {}),
  outputFileTracingRoot: path.join(__dirname, "../../"),
  reactStrictMode: true,
  transpilePackages: ["@codemind/shared", "@codemind/ui"],
};

export default nextConfig;
