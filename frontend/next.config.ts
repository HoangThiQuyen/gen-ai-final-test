import type { NextConfig } from "next";

// Browser calls /api/* on the same origin; Next forwards to FastAPI. No CORS needed,
// and the httpOnly JWT cookie stays first-party.
// Rewrites are resolved at build time: Docker sets API_URL=http://api:8000 before `next build`.
const API_URL = process.env.API_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  output: "standalone",
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_URL}/:path*` }];
  },
};

export default nextConfig;
