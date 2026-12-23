import type { Metadata } from "next";
import { OrderLookup } from "@/components/orders/order-lookup";

export const metadata: Metadata = {
  title: "Demo order lookup",
  description: "Read-only owner-scoped order lookup for the synthetic restaurant assistant demonstration.",
  robots: { index: false, follow: false },
};

export default function OrdersPage() {
  return <OrderLookup />;
}
