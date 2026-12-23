import type { Metadata } from "next";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { brand } from "@/lib/brand";

export const metadata: Metadata = {
  title: "About this demo",
  description: "How the restaurant assistant prototype works, what its synthetic data represents, and where its limits are.",
  alternates: { canonical: "/about" },
};

export default function AboutPage() {
  return <article className="content-page">
    <Badge tone="olive">About the prototype</Badge>
    <h1>A demonstration of a more thoughtful restaurant assistant.</h1>
    <p className="content-lede">{brand.name} is a portfolio project. It demonstrates how an AI assistant can combine supplied policy information with typed tools while making uncertainty and action boundaries visible.</p>
    <div className="content-grid">
      <Card><CardContent><h2>Synthetic by design</h2><p>Restaurant, menu, customer, order and reservation records in the backend are generated fixtures. They do not describe an operating restaurant or real customers. The photography is illustrative and is not evidence of a venue.</p></CardContent></Card>
      <Card><CardContent><h2>Operations are mock</h2><p>No point-of-sale, payment, booking provider or live restaurant menu is integrated. The assistant can invoke synthetic demo tools, but this website does not place orders, create real reservations, check live availability or promise service.</p></CardContent></Card>
      <Card><CardContent><h2>AI has limits</h2><p>Assistant responses can be incomplete or wrong, and source citations do not guarantee that an answer is correct. Do not rely on generated text for allergy or medical decisions. Confirm important details with a real provider.</p></CardContent></Card>
      <Card><CardContent><h2>Actions need clear approval</h2><p>Reservation proposals and human handoffs may create synthetic records in the shared backend demo session. Reservation changes follow a proposal and explicit confirmation flow; this website can display a proposal but does not provide confirm or reject controls.</p></CardContent></Card>
    </div>
  </article>;
}
