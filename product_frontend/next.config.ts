import type { NextConfig } from "next";

const backend = process.env.BACKEND_ORIGIN ?? "http://localhost:8000";
const nextConfig: NextConfig = {
  output: process.env.FRONTEND_STANDALONE === "true" ? "standalone" : undefined,
  trailingSlash: true,
  async redirects() {
    // The local Google callback uses localhost and Django's session cookie is host-only.
    // Start authentication on that same host before the backend creates the login state.
    return process.env.NODE_ENV === "development" ? [{
      source: "/api/v1/auth/google/start/",
      has: [{ type: "host", value: "127\\.0\\.0\\.1" }],
      destination: "http://localhost:3000/api/v1/auth/google/start/",
      permanent: false,
    }] : [];
  },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${backend}/api/:path*/` }];
  },
};
export default nextConfig;
