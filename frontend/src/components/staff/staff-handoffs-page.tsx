"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { assignHandoff, getHandoffs, resolveHandoff, type StaffHandoff, StaffApiError, type StaffRole } from "@/lib/staff-api";

export function StaffHandoffsPage() {
  const [items, setItems] = useState<StaffHandoff[]>([]);
  const [status, setStatus] = useState("open");
  const [role, setRole] = useState<StaffRole>("staff_viewer");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);

  async function load(filter = status) {
    setLoading(true);
    setError(null);
    try {
      const result = await getHandoffs(filter);
      setItems(result.items);
      const response = await fetch("/api/staff/session", { cache: "no-store" });
      if (response.ok) setRole((await response.json() as { role: StaffRole }).role);
    } catch (cause) { setError(cause instanceof StaffApiError ? cause.message : "The handoff queue could not be loaded."); }
    finally { setLoading(false); }
  }

  useEffect(() => {
    let active = true;
    void getHandoffs("open").then(async (result) => {
      if (active) setItems(result.items);
      const response = await fetch("/api/staff/session", { cache: "no-store" });
      if (active && response.ok) setRole((await response.json() as { role: StaffRole }).role);
    }).catch((cause: unknown) => {
      if (active) setError(cause instanceof StaffApiError ? cause.message : "The handoff queue could not be loaded.");
    }).finally(() => {
      if (active) setLoading(false);
    });
    return () => { active = false; };
  }, []);

  async function act(item: StaffHandoff, action: "assign" | "resolve") {
    setBusyId(item.id);
    setError(null);
    try {
      if (action === "assign") await assignHandoff(item.id);
      else await resolveHandoff(item.id);
      await load(status);
    } catch (cause) { setError(cause instanceof StaffApiError ? cause.message : "The handoff action could not be completed."); }
    finally { setBusyId(null); }
  }

  return <section className="staff-page" aria-labelledby="staff-handoffs-title">
    <Badge tone="olive">Protected customer handoff queue</Badge><h1 id="staff-handoffs-title">Handoffs</h1>
    <p className="staff-lede">Only the submitted handoff summary is shown. Conversation history, prompts and model traces are not included.</p>
    <label className="staff-filter" htmlFor="handoff-filter">Queue status</label>
    <select id="handoff-filter" value={status} onChange={(event) => { setStatus(event.target.value); void load(event.target.value); }}>
      <option value="open">Open</option><option value="in_progress">In progress</option><option value="resolved">Resolved</option><option value="all">All statuses</option>
    </select>
    {loading && <p role="status">Loading handoffs…</p>}
    {error && <div className="staff-error" role="alert"><p>{error}</p><Button variant="secondary" onClick={() => void load()}>Retry</Button></div>}
    {!loading && !error && items.length === 0 && <Card><CardContent><h2>No matching handoffs</h2><p>The protected API returned an empty queue for this filter.</p></CardContent></Card>}
    <div className="staff-list">{items.map((item) => <Card key={item.id}><CardContent>
      <div className="staff-item-heading"><div><Badge tone={item.status === "resolved" ? "neutral" : "terracotta"}>{item.status.replaceAll("_", " ")}</Badge><h2>Ticket {item.id.slice(0, 8)}</h2></div><time dateTime={item.created_at}>{new Date(item.created_at).toLocaleString()}</time></div>
      <dl className="staff-detail-list"><div><dt>Reason</dt><dd>{item.reason.replaceAll("_", " ")}</dd></div><div><dt>Submitted summary</dt><dd>{item.summary}</dd></div><div><dt>Assigned staff</dt><dd>{item.assigned_staff_id ?? "Unassigned"}</dd></div></dl>
      {role === "staff_operator" && item.status !== "resolved" && <div className="staff-actions">{item.status === "open" && <Button size="small" onClick={() => void act(item, "assign")} disabled={busyId === item.id}>{busyId === item.id ? "Updating…" : "Assign to me"}</Button>}<Button size="small" variant="secondary" onClick={() => void act(item, "resolve")} disabled={busyId === item.id}>{busyId === item.id ? "Updating…" : "Resolve"}</Button></div>}
    </CardContent></Card>)}</div>
  </section>;
}
