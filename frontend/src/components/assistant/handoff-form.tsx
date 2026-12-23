"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { createHandoff, type HandoffResponse, WebsiteApiError } from "@/lib/website-api";

type HandoffReason = "customer_request" | "allergy_question" | "service_issue" | "other";

export function HandoffForm() {
  const [reason, setReason] = useState<HandoffReason>("customer_request");
  const [summary, setSummary] = useState("");
  const [response, setResponse] = useState<HandoffResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [uncertainSummary, setUncertainSummary] = useState<string | null>(null);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = summary.trim();
    if (trimmed.length < 3 || trimmed.length > 500 || trimmed === uncertainSummary) return;
    setSubmitting(true);
    setError(null);
    setResponse(null);
    try {
      setResponse(await createHandoff(reason, trimmed));
      setSummary("");
      setUncertainSummary(null);
    } catch (cause) {
      setUncertainSummary(trimmed);
      if (cause instanceof WebsiteApiError && cause.status === 401) setError("The configured demo session is not authorized.");
      else if (cause instanceof WebsiteApiError && cause.status === 422) setError("The backend rejected this handoff request. Check the summary and try a new request.");
      else setError("The handoff result could not be verified. The endpoint has no idempotency key, so this exact request is locked to prevent duplicate tickets.");
    } finally {
      setSubmitting(false);
    }
  }

  return <section className="handoff-section" aria-labelledby="handoff-heading">
    <div className="handoff-intro"><Badge tone="terracotta">Synthetic demo ticket</Badge><h2 id="handoff-heading">Request a human handoff</h2><p>This sends a short summary to the demo backend and creates a synthetic ticket. It does not guarantee a real person will respond. Share only the minimum information needed; never include personal, payment, health or allergy details.</p></div>
    <Card><CardContent>
      <form className="handoff-form" onSubmit={submit}>
        <label htmlFor="handoff-reason">Reason</label>
        <select id="handoff-reason" value={reason} onChange={(event) => setReason(event.target.value as HandoffReason)}>
          <option value="customer_request">Customer request</option>
          <option value="service_issue">Service issue</option>
          <option value="allergy_question">Allergy question</option>
          <option value="other">Other</option>
        </select>
        <label htmlFor="handoff-summary">Short summary</label>
        <Input id="handoff-summary" value={summary} onChange={(event) => setSummary(event.target.value)} maxLength={500} minLength={3} placeholder="Describe the request without personal details" />
        <div className="composer-meta"><span>Minimum 3, maximum 500 characters</span><span>{summary.length}/500</span></div>
        <Button type="submit" disabled={submitting || summary.trim().length < 3 || summary.trim() === uncertainSummary}>{submitting ? "Sending…" : "Submit handoff"}</Button>
        {uncertainSummary && summary.trim() === uncertainSummary && <Button type="button" variant="quiet" size="small" onClick={() => { setSummary(""); setUncertainSummary(null); setError(null); }}>Clear locked request</Button>}
      </form>
      {error && <div className="operation-error" role="alert">{error}</div>}
      {response && <div className="handoff-result" role="status"><Badge tone="olive">Returned by FastAPI</Badge><p>Ticket reference: <strong>{response.ticket_reference}</strong></p><p>Status: <strong>{response.status.replaceAll("_", " ")}</strong></p></div>}
    </CardContent></Card>
  </section>;
}
