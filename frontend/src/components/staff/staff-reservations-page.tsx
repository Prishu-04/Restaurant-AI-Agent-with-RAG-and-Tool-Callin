"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { getReservation, getReservations, type StaffReservation, StaffApiError } from "@/lib/staff-api";

export function StaffReservationsPage() {
  const [query, setQuery] = useState("");
  const [items, setItems] = useState<StaffReservation[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [details, setDetails] = useState<Record<string, StaffReservation>>({});
  const [detailError, setDetailError] = useState<string | null>(null);

  async function load(value = query) {
    setLoading(true);
    setError(null);
    try { setItems((await getReservations(value)).items); }
    catch (cause) { setError(cause instanceof StaffApiError ? cause.message : "Reservations could not be loaded."); }
    finally { setLoading(false); }
  }

  async function loadDetails(id: string) {
    setDetailError(null);
    try {
      const result = await getReservation(id);
      setDetails((current) => ({ ...current, [id]: result }));
    } catch (cause) {
      setDetailError(cause instanceof StaffApiError ? cause.message : "Reservation details could not be loaded.");
    }
  }

  useEffect(() => {
    let active = true;
    void getReservations("").then((result) => {
      if (active) setItems(result.items);
    }).catch((cause: unknown) => {
      if (active) setError(cause instanceof StaffApiError ? cause.message : "Reservations could not be loaded.");
    }).finally(() => {
      if (active) setLoading(false);
    });
    return () => { active = false; };
  }, []);

  return <section className="staff-page" aria-labelledby="staff-reservations-title">
    <Badge tone="olive">Authorized read-only view</Badge><h1 id="staff-reservations-title">Reservations</h1>
    <p className="staff-lede">Search synthetic reservation codes and review date, party size and status. No staff reservation mutation is supported by the current backend policy.</p>
    <form className="staff-search" onSubmit={(event) => { event.preventDefault(); void load(); }}>
      <label htmlFor="staff-reservation-search">Reservation code prefix</label><Input id="staff-reservation-search" value={query} onChange={(event) => setQuery(event.target.value)} maxLength={32} />
      <Button type="submit" disabled={loading}>Search</Button>
    </form>
    {loading && <p role="status">Loading reservations…</p>}
    {error && <div className="staff-error" role="alert"><p>{error}</p><Button variant="secondary" onClick={() => void load()}>Retry</Button></div>}
    {!loading && !error && items.length === 0 && <Card><CardContent><h2>No matching reservations</h2><p>The protected API returned no results for this search.</p></CardContent></Card>}
    <div className="staff-list">{items.map((item) => <Card key={item.id}><CardContent>
      <div className="staff-item-heading"><h2>{item.reservation_code}</h2><Badge tone={item.status === "confirmed" ? "olive" : "neutral"}>{item.status.replaceAll("_", " ")}</Badge></div>
      <dl className="staff-detail-list"><div><dt>Date and time</dt><dd><time dateTime={item.starts_at}>{new Date(item.starts_at).toLocaleString()}</time></dd></div><div><dt>Party size</dt><dd>{item.party_size}</dd></div></dl>
      <Button size="small" variant="quiet" onClick={() => void loadDetails(item.id)}>Refresh protected details</Button>
      {details[item.id] && <p className="staff-detail-confirmation" role="status">Verified by record lookup: {details[item.id].reservation_code} · {details[item.id].status} · party of {details[item.id].party_size}</p>}
    </CardContent></Card>)}</div>
    {detailError && <p className="staff-error" role="alert">{detailError}</p>}
  </section>;
}
