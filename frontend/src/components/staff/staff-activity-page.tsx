"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { getStaffActivity, type StaffActivity, StaffApiError } from "@/lib/staff-api";

export function StaffActivityPage() {
  const [items, setItems] = useState<StaffActivity[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    void getStaffActivity().then((result) => setItems(result.items))
      .catch((cause: unknown) => setError(cause instanceof StaffApiError ? cause.message : "Activity could not be loaded."))
      .finally(() => setLoading(false));
  }, []);
  return <section className="staff-page" aria-labelledby="staff-activity-title">
    <Badge tone="olive">Redacted authorized activity</Badge><h1 id="staff-activity-title">Activity</h1>
    <p className="staff-lede">This feed contains event names, record references, outcomes and timestamps. It excludes conversation text, audit metadata, prompts, credentials and internal traces.</p>
    {loading && <p role="status">Loading activity…</p>}
    {error && <p className="staff-error" role="alert">{error}</p>}
    {!loading && !error && items.length === 0 && <Card><CardContent><h2>No recorded activity</h2></CardContent></Card>}
    <div className="staff-list">{items.map((item) => <Card key={item.id}><CardContent>
      <div className="staff-item-heading"><h2>{item.event_type.replaceAll(".", " · ").replaceAll("_", " ")}</h2><Badge tone={item.outcome === "allowed" ? "olive" : "neutral"}>{item.outcome}</Badge></div>
      <p>{item.entity_type}{item.entity_id ? ` · ${item.entity_id}` : ""}</p><time dateTime={item.created_at}>{new Date(item.created_at).toLocaleString()}</time>
    </CardContent></Card>)}</div>
  </section>;
}
