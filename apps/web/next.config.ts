import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  transpilePackages: ["@codemind/shared", "@codemind/ui"],
};

export default nextConfig;
