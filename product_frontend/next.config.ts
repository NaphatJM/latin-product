import type { NextConfig } from "next";

const backend = process.env.BACKEND_ORIGIN ?? "http://localhost:8000";
const nextConfig: NextConfig = {
  output: process.env.FRONTEND_STANDALONE === "true" ? "standalone" : undefined,
  trailingSlash: true,
  async redirects() {
    // The local Google callback uses localhost. Canonicalize the loopback host
    // before OAuth starts so Django can read the same host-only session cookie.
    return [{
      source: "/:path*",
      has: [{ type: "host", value: "127\\.0\\.0\\.1" }],
      destination: "http://localhost:3000/:path*",
      permanent: false,
    }];
  },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${backend}/api/:path*/` }];
  },
};
export default nextConfig;
