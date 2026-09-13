import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  // The farmer may be on 3G. Keep the first load small and measurable.
  experimental: {
    optimizePackageImports: ["@tanstack/react-query"],
  },
  output: process.env.NEXT_OUTPUT === "standalone" ? "standalone" : undefined,
};

export default nextConfig;
