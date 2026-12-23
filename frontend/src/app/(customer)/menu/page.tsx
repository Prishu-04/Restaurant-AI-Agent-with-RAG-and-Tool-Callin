import type { Metadata } from "next";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";

export const metadata: Metadata = {
  title: "Menu information unavailable",
  description: "The demonstration website is not connected to a public, verified menu service.",
};

export default function MenuPage() {
  return <section className="content-page menu-page" aria-labelledby="menu-title">
    <Badge tone="terracotta">Menu feed not connected</Badge>
    <h1 id="menu-title">Menu information is not available here yet.</h1>
    <p className="content-lede">The backend has internal menu lookup tools for a synthetic demo session, but it does not provide the dedicated public menu API this page needs.</p>
    <Card className="menu-unavailable-card"><CardContent>
      <h2>No live menu data</h2>
      <p>We are not displaying illustrative dishes, prices, allergens or availability as current restaurant facts. The page will show verified menu details after a public, typed API contract is available.</p>
      <ul><li>Public catalogue and category contract: not available</li><li>Current prices and availability: not verified</li><li>Ordering and reservations: not offered on this website</li></ul>
    </CardContent></Card>
  </section>;
}
