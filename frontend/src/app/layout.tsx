import type { Metadata } from "next";
import "./globals.css";
import { brand } from "@/lib/brand";

export const metadata: Metadata = {
  metadataBase: new URL(process.env.SITE_URL ?? "http://localhost:3000"),
  title: {
    default: brand.name,
    template: `%s | ${brand.shortName}`,
  },
  description: "Explore a restaurant assistant prototype with synthetic menu information, structured demo tools, and explicit action boundaries.",
  applicationName: brand.name,
  openGraph: {
    title: brand.name,
    description: "A restaurant assistant prototype using synthetic information and explicit action boundaries.",
    type: "website",
    siteName: brand.name,
    url: "/",
    images: [{ url: "/images/restaurant-table.jpg", width: 1800, height: 1200, alt: "Illustrative restaurant table setting" }],
  },
  twitter: { card: "summary_large_image", title: brand.name, description: "A restaurant assistant prototype using synthetic information." },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" data-scroll-behavior="smooth">
      <body>{children}</body>
    </html>
  );
}
