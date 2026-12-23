"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { getStaffOverview, type StaffOverview, StaffApiError } from "@/lib/staff-api";

export function StaffOverviewPage() {
  const [overview, setOverview] = useState<StaffOverview | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    setError(null);
    try { setOverview(await getStaffOverview()); }
    catch (cause) { setError(cause instanceof StaffApiError ? cause.message : "The staff overview could not be loaded."); }
    finally { setLoading(false); }
  }

  useEffect(() => {
    let active = true;
    void getStaffOverview().then((result) => {
      if (active) setOverview(result);
    }).catch((cause: unknown) => {
      if (active) setError(cause instanceof StaffApiError ? cause.message : "The staff overview could not be loaded.");
    }).finally(() => {
      if (active) setLoading(false);
    });
    return () => { active = false; };
  }, []);

  const metrics = overview ? [
    ["Open handoffs", overview.handoffs_open], ["In progress", overview.handoffs_in_progress],
    ["Resolved handoffs", overview.handoffs_resolved], ["Confirmed reservations", overview.reservations_confirmed],
    ["Cancelled reservations", overview.reservations_cancelled],
  ] as const : [];

  return <section className="staff-page" aria-labelledby="staff-home-title">
    <Badge tone="olive">Authorized operational summary</Badge>
    <h1 id="staff-home-title">Staff overview</h1>
    <p className="staff-lede">Live counts from the protected FastAPI workspace API. The page contains synthetic demonstration records only.</p>
    {loading && <p role="status">Loading current staff counts…</p>}
    {error && <div className="staff-error" role="alert"><p>{error}</p><button type="button" onClick={() => void load()}>Retry</button></div>}
    {!loading && overview && <div className="staff-metric-grid">{metrics.map(([label, value]) => <Card key={label}><CardContent><p>{label}</p><strong>{value}</strong></CardContent></Card>)}</div>}
  </section>;
}
