import type { MetadataRoute } from "next";

const baseUrl = process.env.SITE_URL ?? "http://localhost:3000";

export default function sitemap(): MetadataRoute.Sitemap {
  return ["/", "/menu", "/about", "/privacy"].map((path) => ({ url: new URL(path, baseUrl).toString() }));
}
