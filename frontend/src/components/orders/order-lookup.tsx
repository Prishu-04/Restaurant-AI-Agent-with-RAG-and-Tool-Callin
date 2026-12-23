"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { lookupOrder, type OrderStatusResult, WebsiteApiError } from "@/lib/website-api";

function errorText(error: unknown) {
  if (error instanceof WebsiteApiError && error.status === 404) return "No matching order is available for this demo session.";
  if (error instanceof WebsiteApiError && (error.status === 401 || error.status === 403)) return "This demo session cannot access an order. No order details were returned.";
  if (error instanceof WebsiteApiError && error.status === 429) return "Too many requests. Wait a moment and try again.";
  if (error instanceof WebsiteApiError && error.status === 503) return "The order service is unavailable. Please try again.";
  return "We could not retrieve an order for this demo session.";
}

function validOrder(value: unknown): value is OrderStatusResult {
  if (value === null || typeof value !== "object") return false;
  const order = value as Record<string, unknown>;
  return typeof order.order_code === "string"
    && ["received", "preparing", "ready", "completed", "cancelled"].includes(String(order.status))
    && ["pickup", "delivery"].includes(String(order.fulfillment_type))
    && (typeof order.estimated_ready_at === "string" || order.estimated_ready_at === null);
}

export function OrderLookup() {
  const [orderCode, setOrderCode] = useState("");
  const [result, setResult] = useState<OrderStatusResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function lookup(code: string) {
    code = code.trim();
    if (!code || code.length > 32) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const response = await lookupOrder(code);
      if (response.status !== "ok" || !validOrder(response.data)) throw new Error("Invalid order response.");
      setResult(response.data);
    } catch (cause) {
      setError(errorText(cause));
    } finally {
      setLoading(false);
    }
  }

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await lookup(orderCode);
  }

  return <section className="content-page order-page" aria-labelledby="order-title">
    <Badge tone="olive">Read-only synthetic lookup</Badge>
    <h1 id="order-title">Check a demo order.</h1>
    <p className="content-lede">Order code is a lookup value, not proof of ownership. FastAPI checks it against the customer attached to the configured demo session before returning any details.</p>
    <div className="shared-scope-alert"><strong>Shared demo session:</strong> this public prototype is not personal authentication. Use synthetic demo codes only.</div>
    <form className="order-form" onSubmit={submit}>
      <label htmlFor="order-code">Order code</label>
      <div><Input id="order-code" value={orderCode} onChange={(event) => setOrderCode(event.target.value)} maxLength={32} autoComplete="off" placeholder="Enter a synthetic order code" required /><Button type="submit" disabled={loading || !orderCode.trim()}>{loading ? "Looking up…" : "Check status"}</Button></div>
    </form>
    {loading && <p className="operation-loading" role="status">Checking the owner-scoped order lookup…</p>}
    {error && <div className="operation-error" role="alert"><p>{error}</p><Button type="button" variant="secondary" onClick={() => void lookup(orderCode)} disabled={loading}>Try again</Button></div>}
    {result && <Card className="operation-result"><CardContent>
      <Badge tone="olive">Returned by FastAPI</Badge><h2>Order {result.order_code}</h2>
      <dl><div><dt>Status</dt><dd>{result.status.replaceAll("_", " ")}</dd></div><div><dt>Fulfillment</dt><dd>{result.fulfillment_type}</dd></div><div><dt>Estimated ready time</dt><dd>{result.estimated_ready_at ? result.estimated_ready_at : "Not provided by the backend"}</dd></div></dl>
    </CardContent></Card>}
  </section>;
}
