import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "KobIQ",
    short_name: "KobIQ",
    description: "Student financial intelligence: understand your money, protect your decisions, find opportunities.",
    start_url: "/app",
    scope: "/",
    display: "standalone",
    background_color: "#f6f7fb",
    theme_color: "#10172a",
    icons: [
      { src: "/icon-192.png", sizes: "192x192", type: "image/png", purpose: "any" },
      { src: "/icon-512.png", sizes: "512x512", type: "image/png", purpose: "any" },
      { src: "/icon-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
