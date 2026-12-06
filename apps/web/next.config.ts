import type { NextConfig } from "next";
import path from "node:path";

const config: NextConfig = {
  output: "standalone",
  poweredByHeader: false,
  reactStrictMode: true,
  outputFileTracingRoot: path.resolve(import.meta.dirname, "../.."),
  transpilePackages: ["@fincopilot/ui", "@fincopilot/api-client"],
  experimental: { cpus: 1, webpackMemoryOptimizations: true },
  async rewrites() {
    // Fixed private API origin; no caller-selected upstream or browser secret.
    return [
      {
        source: "/api/auth/:path*",
        destination: "http://api:8000/api/auth/:path*",
      },
      {
        source: "/api/v1/:path*",
        destination: "http://api:8000/api/v1/:path*",
      },
    ];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          {
            key: "Content-Security-Policy",
            value:
              "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.quiltt.io/v1/connector.js; " +
              "style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; " +
              "frame-src https://*.quiltt.io https://*.quiltt.app; object-src 'none'; base-uri 'self'; " +
              "form-action 'self'; frame-ancestors 'none'",
          },
        ],
      },
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "no-referrer" },
          { key: "X-Frame-Options", value: "DENY" },
        ],
      },
    ];
  },
};
export default config;
