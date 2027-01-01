import type { NextConfig } from "next";
import createNextIntlPlugin from "next-intl/plugin";

const apiUrl = process.env.KNITOVA_API_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  poweredByHeader: false,
  agentRules: false,
  experimental: {
    agentUpgrade: false,
    // Photos may have 20 MB. The API enforces that; a lower limit here would cut them off.
    proxyClientMaxBodySize: "25mb",
    // Reading a description may take two attempts of 60 seconds. The default is 30 seconds.
    proxyTimeout: 130_000,
  },
  // The browser only talks to this site; requests to the API are passed on.
  rewrites: async () => [{ source: "/api/v1/:path*", destination: `${apiUrl}/api/v1/:path*` }],
  turbopack: {
    rules: { "*.css": { loaders: ["@tailwindcss/turbopack"], as: "*.css" } },
  },
};

export default createNextIntlPlugin("./src/i18n/request.ts")(nextConfig);
