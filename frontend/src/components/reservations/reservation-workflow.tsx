"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  checkAvailability,
  confirmAction,
  getAction,
  lookupReservation,
  proposeReservation,
  proposeReservationCancellation,
  rejectAction,
  type ActionCard,
  type ReservationResult,
  WebsiteApiError,
} from "@/lib/website-api";

type ProposalRetry =
  | { kind: "create"; startsAt: string; partySize: number; key: string }
  | { kind: "cancel"; reservationCode: string; key: string };

function localDateTimeWithOffset(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) throw new Error("Choose a valid date and time.");
  const offset = -date.getTimezoneOffset();
  const sign = offset >= 0 ? "+" : "-";
  const hours = String(Math.floor(Math.abs(offset) / 60)).padStart(2, "0");
  const minutes = String(Math.abs(offset) % 60).padStart(2, "0");
  const local = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}T${String(date.getHours()).padStart(2, "0")}:${String(date.getMinutes()).padStart(2, "0")}`;
  return `${local}${sign}${hours}:${minutes}`;
}

function explainError(error: unknown) {
  if (error instanceof WebsiteApiError && error.status === 401) return "The configured demo session is not authorized.";
  if (error instanceof WebsiteApiError && error.status === 404) return "No matching reservation was returned for this demo session.";
  if (error instanceof WebsiteApiError && error.status === 409) return "The backend says this proposal is no longer in a valid state. Check its status before continuing.";
  if (error instanceof WebsiteApiError && error.status === 410) return "This proposal has expired. The backend did not confirm the reservation change.";
  if (error instanceof WebsiteApiError && error.status === 429) return "Too many requests. Wait a moment and try again.";
  if (error instanceof WebsiteApiError && error.status === 503) return "The reservation service is unavailable. Check status before repeating any action.";
  if (error instanceof WebsiteApiError && error.status === 504) return "The request timed out. Its final state is not yet known; check the proposal status.";
  return "The reservation request could not be completed. Check the backend status before continuing.";
}

function ActionReview({ action, busy, onConfirm, onReject }: { action: ActionCard; busy: boolean; onConfirm: () => void; onReject: () => void }) {
  const expiredByClock = Date.parse(action.expires_at) <= Date.now();
  const actionable = action.status === "proposed" && !expiredByClock;
  return <Card className="reservation-review"><CardContent>
    <Badge tone={actionable ? "terracotta" : "neutral"}>{actionable ? "Pending your decision" : `Backend status: ${action.status}`}</Badge>
    <h2>{action.action === "create_reservation" ? "Review this reservation proposal" : "Review this cancellation proposal"}</h2>
    <dl className="reservation-details">
      <div><dt>Proposed operation</dt><dd>{action.action === "create_reservation" ? "Create reservation" : "Cancel reservation"}</dd></div>
      {action.reservation && <>
        <div><dt>Date</dt><dd>{action.reservation.date}</dd></div>
        <div><dt>Local time and timezone</dt><dd>{action.reservation.local_time} · {action.reservation.timezone}</dd></div>
        <div><dt>Party size</dt><dd>{action.reservation.party_size}</dd></div>
      </>}
      {action.reservation_code && <div><dt>Reservation code</dt><dd>{action.reservation_code}</dd></div>}
      <div><dt>Action ID</dt><dd>{action.id}</dd></div>
      <div><dt>Expires at</dt><dd>{action.expires_at}</dd></div>
    </dl>
    <p className="proposal-invariant">A proposal is not a confirmed reservation. The backend checks status, expiry and capacity again during confirmation.</p>
    {expiredByClock && action.status === "proposed" && <p className="operation-error-text">The expiry time has passed on this device. Ask the backend for the current status before acting.</p>}
    {actionable && <div className="reservation-actions"><Button type="button" onClick={onConfirm} disabled={busy}>Confirm this exact proposal</Button><Button type="button" variant="secondary" onClick={onReject} disabled={busy}>Reject proposal</Button></div>}
  </CardContent></Card>;
}

export function ReservationWorkflow() {
  const [mode, setMode] = useState<"create" | "cancel">("create");
  const [startsAt, setStartsAt] = useState("");
  const [partySize, setPartySize] = useState("2");
  const [reservationCode, setReservationCode] = useState("");
  const [reservation, setReservation] = useState<ReservationResult | null>(null);
  const [available, setAvailable] = useState<boolean | null>(null);
  const [availabilityBusy, setAvailabilityBusy] = useState(false);
  const [action, setAction] = useState<ActionCard | null>(null);
  const [proposalRetry, setProposalRetry] = useState<ProposalRetry | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [outcome, setOutcome] = useState<string | null>(null);

  async function checkSlot(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setOutcome(null);
    setAction(null);
    setAvailable(null);
    setAvailabilityBusy(true);
    try {
      const result = await checkAvailability(localDateTimeWithOffset(startsAt), Number(partySize));
      if (result.status !== "ok" || typeof result.data.available !== "boolean") throw new Error("Invalid availability response.");
      setAvailable(result.data.available);
    } catch (cause) {
      setError(explainError(cause));
    } finally {
      setAvailabilityBusy(false);
    }
  }

  async function sendProposal(retry = proposalRetry) {
    if (!retry) return;
    setBusy(true);
    setError(null);
    setOutcome(null);
    try {
      const result = retry.kind === "create"
        ? await proposeReservation(retry.startsAt, retry.partySize, retry.key)
        : await proposeReservationCancellation(retry.reservationCode, retry.key);
      if (result.status !== "ok" || result.data.status !== "proposed") throw new Error("The backend did not return a proposal.");
      const actionResponse = await getAction(result.data.id);
      setAction(actionResponse.action);
      setProposalRetry(null);
    } catch (cause) {
      setError(explainError(cause));
      setProposalRetry(retry);
    } finally {
      setBusy(false);
    }
  }

  function proposeCreate() {
    let startsAtIso: string;
    try {
      startsAtIso = localDateTimeWithOffset(startsAt);
    } catch {
      setError("Choose a valid date and time.");
      return;
    }
    const retry: ProposalRetry = { kind: "create", startsAt: startsAtIso, partySize: Number(partySize), key: crypto.randomUUID() };
    setProposalRetry(retry);
    void sendProposal(retry);
  }

  async function findReservation(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setOutcome(null);
    setReservation(null);
    setAction(null);
    try {
      const response = await lookupReservation(reservationCode.trim());
      if (response.status !== "ok" || typeof response.data.reservation_code !== "string") throw new Error("Invalid reservation response.");
      setReservation(response.data);
    } catch (cause) {
      setError(explainError(cause));
    } finally {
      setBusy(false);
    }
  }

  function proposeCancellation() {
    if (!reservation) return;
    const retry: ProposalRetry = { kind: "cancel", reservationCode: reservation.reservation_code, key: crypto.randomUUID() };
    setProposalRetry(retry);
    void sendProposal(retry);
  }

  async function refreshActionStatus(actionId: string) {
    try {
      const current = (await getAction(actionId)).action;
      setAction(current);
      if (current.status === "executed") {
        setOutcome("The backend reports that this proposal was executed.");
      } else if (current.status === "expired") {
        setOutcome("The backend reports that this proposal expired. No success is shown.");
      } else if (current.status === "rejected") {
        setOutcome("The backend reports that this proposal was rejected.");
      } else if (current.status === "proposed") {
        setOutcome("The backend still reports a pending proposal. Review it before choosing an action again.");
      } else {
        setOutcome(`The backend returned status: ${current.status}.`);
      }
    } catch {
      setError("The proposal status could not be verified. No reservation success is shown.");
    }
  }

  async function confirm() {
    if (!action) return;
    setBusy(true);
    setError(null);
    setOutcome(null);
    try {
      const result = await confirmAction(action.id);
      setOutcome(result.status === "confirmed"
        ? `Backend confirmed the reservation${result.reservation_code ? ` (${result.reservation_code})` : ""}.`
        : `Backend confirmed the cancellation${result.reservation_code ? ` (${result.reservation_code})` : ""}.`);
      setAction({ ...action, status: "executed" });
    } catch (cause) {
      setError(explainError(cause));
      await refreshActionStatus(action.id);
    } finally {
      setBusy(false);
    }
  }

  async function reject() {
    if (!action) return;
    setBusy(true);
    setError(null);
    setOutcome(null);
    try {
      await rejectAction(action.id);
      setAction({ ...action, status: "rejected" });
      setOutcome("The backend rejected the proposal. No reservation change was confirmed.");
    } catch (cause) {
      setError(explainError(cause));
      await refreshActionStatus(action.id);
    } finally {
      setBusy(false);
    }
  }

  const currentTimezone = Intl.DateTimeFormat().resolvedOptions().timeZone || "local timezone";

  return <section className="content-page reservation-page" aria-labelledby="reservation-title">
    <Badge tone="olive">Backend-controlled reservation workflow</Badge>
    <h1 id="reservation-title">Reservations</h1>
    <p className="content-lede">This workflow uses synthetic records in the configured shared demo session. Availability is a snapshot; FastAPI rechecks expiry and capacity when you confirm.</p>
    <div className="shared-scope-alert"><strong>Demo scope:</strong> no real booking is made. Do not use personal or real reservation details.</div>
    <div className="reservation-mode" role="group" aria-label="Reservation operation">
      <Button type="button" variant={mode === "create" ? "primary" : "secondary"} aria-pressed={mode === "create"} onClick={() => { setMode("create"); setError(null); setOutcome(null); }}>New reservation</Button>
      <Button type="button" variant={mode === "cancel" ? "primary" : "secondary"} aria-pressed={mode === "cancel"} onClick={() => { setMode("cancel"); setError(null); setOutcome(null); }}>Request cancellation</Button>
    </div>

    {mode === "create" && <form className="reservation-form" onSubmit={checkSlot}>
      <h2>Check a time</h2>
      <p>Time entered in your device timezone: <strong>{currentTimezone}</strong>. Review the timezone returned in the backend proposal before confirming.</p>
      <label htmlFor="reservation-time">Date and time</label>
      <Input id="reservation-time" type="datetime-local" value={startsAt} onChange={(event) => { setStartsAt(event.target.value); setAvailable(null); setProposalRetry(null); }} required />
      <label htmlFor="party-size">Party size</label>
      <Input id="party-size" type="number" min={1} max={20} value={partySize} onChange={(event) => { setPartySize(event.target.value); setAvailable(null); setProposalRetry(null); }} required />
      <Button type="submit" disabled={availabilityBusy || busy || Boolean(proposalRetry)}>{availabilityBusy ? "Checking availability…" : "Check availability"}</Button>
      {available === true && <div className="availability-feedback" role="status"><strong>Backend reports this slot is available right now.</strong><p>Availability can change before confirmation. You can ask the backend to create a review proposal.</p><Button type="button" onClick={proposeCreate} disabled={busy}>Create proposal for review</Button></div>}
      {available === false && <p className="operation-error-text" role="status">The backend reports no availability for this requested slot.</p>}
    </form>}

    {mode === "cancel" && <div className="reservation-form">
      <form onSubmit={findReservation}>
        <h2>Find a synthetic reservation</h2>
        <p>The reservation code is only a lookup value. FastAPI checks it against the customer attached to the configured session.</p>
        <label htmlFor="reservation-code">Reservation code</label>
        <div className="operation-input-row"><Input id="reservation-code" value={reservationCode} onChange={(event) => { setReservationCode(event.target.value); setReservation(null); setProposalRetry(null); }} maxLength={32} autoComplete="off" required /><Button type="submit" disabled={busy || Boolean(proposalRetry)}>{busy ? "Looking up…" : "Find reservation"}</Button></div>
      </form>
      {reservation && <Card className="operation-result"><CardContent>
        <Badge tone="neutral">Returned by FastAPI</Badge><h3>Reservation {reservation.reservation_code}</h3>
        <p>{reservation.party_size} people · {reservation.starts_at} · backend status: {reservation.status}</p>
        {reservation.status === "confirmed" && <Button type="button" onClick={proposeCancellation} disabled={busy}>Request cancellation proposal</Button>}
      </CardContent></Card>}
    </div>}

    {proposalRetry && <div className="proposal-retry-panel" role="status"><p>The proposal request did not return a verified action. Retry with the same server idempotency key to retrieve the same proposal safely.</p><Button type="button" onClick={() => void sendProposal()} disabled={busy}>{busy ? "Checking proposal…" : "Retry proposal safely"}</Button></div>}
    {error && <div className="operation-error" role="alert"><p>{error}</p>{action && <Button type="button" variant="secondary" onClick={() => void refreshActionStatus(action.id)} disabled={busy}>Check proposal status</Button>}</div>}
    {outcome && <p className="operation-outcome" role="status">{outcome}</p>}
    {action && <ActionReview action={action} busy={busy} onConfirm={() => void confirm()} onReject={() => void reject()} />}
    {action && <div className="status-check-row"><Button type="button" variant="quiet" size="small" onClick={() => void refreshActionStatus(action.id)} disabled={busy}>Refresh backend status</Button></div>}
  </section>;
}
