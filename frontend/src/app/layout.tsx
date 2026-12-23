import type { Metadata } from "next";
import "./globals.css";
import { brand } from "@/lib/brand";

export const metadata: Metadata = {
  title: {
    default: brand.name,
    template: `%s | ${brand.shortName}`,
  },
  description: "A Warm Premium presentation foundation for a synthetic restaurant assistant demo.",
  applicationName: brand.name,
  openGraph: {
    title: brand.name,
    description: "A portfolio demonstration of a restaurant assistant using synthetic information.",
    type: "website",
  },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" data-scroll-behavior="smooth">
      <body>{children}</body>
    </html>
  );
}
