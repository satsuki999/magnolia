import os from "node:os";
import type { NextConfig } from "next";

const api = process.env.MAGNOLIA_API_URL ?? "http://127.0.0.1:8100";

function localDevOrigins() {
  const hosts = new Set(["localhost", "127.0.0.1"]);
  for (const addresses of Object.values(os.networkInterfaces())) {
    for (const address of addresses ?? []) {
      if (address.family === "IPv4") hosts.add(address.address);
    }
  }
  return [...hosts];
}

const config: NextConfig = {
  poweredByHeader: false,
  allowedDevOrigins: localDevOrigins(),
  // Même origine pour le navigateur : le cookie de session reste SameSite et l'API n'ouvre pas CORS.
  rewrites: async () => [{ source: "/api/:path*", destination: `${api}/api/:path*` }],
  headers: async () => [
    {
      source: "/:path*",
      headers: [
        { key: "X-Frame-Options", value: "DENY" },
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "Referrer-Policy", value: "no-referrer" },
      ],
    },
  ],
};

export default config;
