"use client";

import { useCallback, useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { getMenu, type MenuItem, type MenuResponse, WebsiteApiError } from "@/lib/website-api";

function formatPrice(item: MenuItem) {
  try {
    return new Intl.NumberFormat("en", { style: "currency", currency: item.currency }).format(item.price_minor / 100);
  } catch {
    return `${(item.price_minor / 100).toFixed(2)} ${item.currency}`;
  }
}

function errorMessage(error: unknown) {
  if (error instanceof WebsiteApiError && error.status === 503) return "The menu service is currently unavailable. Please try again.";
  if (error instanceof WebsiteApiError && error.status === 429) return "Too many menu requests. Wait a moment and try again.";
  return "We could not load verified menu details. Please try again.";
}

export function MenuBrowser() {
  const [catalogue, setCatalogue] = useState<MenuResponse | null>(null);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (filters: { query?: string; category?: string }) => {
    setLoading(true);
    setError(null);
    try {
      setCatalogue(await getMenu(filters));
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const task = window.setTimeout(() => { void load({}); }, 0);
    return () => window.clearTimeout(task);
  }, [load]);

  function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void load({ query, category });
  }

  return <section className="content-page menu-page" aria-labelledby="menu-title">
    <Badge tone="olive">Synthetic demo catalogue</Badge>
    <h1 id="menu-title">Menu information</h1>
    <p className="content-lede">Details below come from the FastAPI menu catalogue. Empty dietary or allergen fields are shown as unspecified, not as a guarantee that an item is free from them.</p>
    <form className="menu-filters" onSubmit={submit}>
      <label htmlFor="menu-search">Search menu</label>
      <Input id="menu-search" value={query} onChange={(event) => setQuery(event.target.value)} maxLength={120} placeholder="Search by item name" />
      <label htmlFor="menu-category">Category</label>
      <select id="menu-category" value={category} onChange={(event) => setCategory(event.target.value)}>
        <option value="">All categories</option>
        {(catalogue?.categories ?? []).map((itemCategory) => <option key={itemCategory} value={itemCategory}>{itemCategory}</option>)}
      </select>
      <Button type="submit" disabled={loading}>Apply filters</Button>
      <Button type="button" variant="quiet" disabled={loading && !catalogue} onClick={() => { setQuery(""); setCategory(""); void load({}); }}>Clear filters</Button>
    </form>
    <p className="menu-demo-note">Synthetic demonstration data · not a live restaurant menu</p>
    {loading && <div className="menu-results" aria-busy="true" role="status"><p>Loading verified menu details…</p><div className="menu-item-skeleton" aria-hidden="true"><i /><i /><i /></div></div>}
    {!loading && error && <div className="menu-error" role="alert"><p>{error}</p><Button type="button" variant="secondary" onClick={() => void load({ query, category })}>Retry</Button></div>}
    {!loading && !error && catalogue && catalogue.items.length === 0 && <Card className="menu-empty"><CardContent><h2>No matching menu items</h2><p>The backend returned no items for these filters.</p><Button type="button" variant="secondary" onClick={() => { setQuery(""); setCategory(""); void load({}); }}>Show all items</Button></CardContent></Card>}
    {!loading && !error && catalogue && catalogue.items.length > 0 && <>
      <p className="menu-result-count" aria-live="polite">Showing {catalogue.items.length} of {catalogue.total} backend results</p>
      <div className="menu-item-grid">{catalogue.items.map((item) => <Card key={item.sku} className="menu-item-card">
        <CardContent>
          <div className="menu-item-topline"><Badge tone="neutral">{item.category}</Badge><span className={`availability ${item.is_available ? "available" : "unavailable"}`}>{item.is_available ? "Available" : "Unavailable"}</span></div>
          <h2>{item.name}</h2>
          <p className="menu-item-description">{item.description.trim() || "Description not provided in the menu data."}</p>
          <p className="menu-item-price">{formatPrice(item)}</p>
          <dl className="menu-item-facts">
            <div><dt>Dietary tags</dt><dd>{item.dietary_tags.length ? item.dietary_tags.join(", ") : "Not specified"}</dd></div>
            <div><dt>Listed allergens</dt><dd>{item.allergens.length ? item.allergens.join(", ") : "Not specified"}</dd></div>
          </dl>
        </CardContent>
      </Card>)}</div>
    </>}
  </section>;
}
