import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  // The article and its metadata share a cached fetch. Keep titles and descriptions
  // in the first HTML head, including on a cold start.
  htmlLimitedBots: /.*/,
  env: {
    NEXT_PUBLIC_API_URL:
      process.env.NEXT_PUBLIC_API_URL ||
      "https://smartnews-api.onrender.com",
  },
};

export default nextConfig;
