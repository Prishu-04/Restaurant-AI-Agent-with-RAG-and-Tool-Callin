import type { Metadata } from "next";
import "./globals.css";
import { brand } from "@/lib/brand";

export const metadata: Metadata = {
  title: {
    default: brand.name,
    template: `%s | ${brand.shortName}`,
  },
  description: "A Warm Premium presentation foundation for a synthetic restaurant assistant demo.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
