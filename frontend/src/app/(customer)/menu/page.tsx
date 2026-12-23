import type { Metadata } from "next";
import { MenuBrowser } from "@/components/menu/menu-browser";

export const metadata: Metadata = {
  title: "Menu",
  description: "Browse exact synthetic menu fields returned by the FastAPI demo catalogue.",
  alternates: { canonical: "/menu" },
};

export default function MenuPage() {
  return <MenuBrowser />;
}
