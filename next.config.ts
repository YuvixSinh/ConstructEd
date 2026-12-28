import type { NextConfig } from "next";

const config: NextConfig = {
  devIndicators: false,
  agentRules: false,
  experimental: { agentUpgrade: false },
  distDir: process.env.TEACHBACK_NEXT_DIST_DIR || ".next",
  serverExternalPackages: [],
};

export default config;
