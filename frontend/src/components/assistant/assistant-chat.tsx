"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  AssistantApiError,
  assistantRequest,
  parseChatResponse,
  parseHistoryResponse,
  type ChatResponse,
  type Citation,
  type HistoryMessage,
} from "@/lib/assistant-contract";

const suggestions = [
  "What does the demo say about reservation confirmation?",
  "Are the opening hours live restaurant information?",
  "What should a customer with a serious allergy know?",
];

type Turn = {
  id: string;
  role: "user" | "assistant";
  message: string;
  citations: Citation[];
  response?: ChatResponse;
};

function formatError(error: unknown) {
  if (!(error instanceof AssistantApiError)) {
    return { title: "The response could not be verified.", detail: "Reload the conversation before sending another message." };
  }
  if (error.status === 504 || error.code === "backend_timeout") {
    return { title: "The assistant took too long to respond.", detail: "The message may have reached the service. Reload the conversation before sending another message." };
  }
  if (error.status === 503 || error.status === 502) {
    return { title: "The assistant service is unavailable.", detail: "Your message was not confirmed. Reload the conversation before trying another message." };
  }
  if (error.status === 429) {
    return { title: "The demo is receiving too many requests.", detail: "Wait a moment, then reload the conversation before continuing." };
  }
  if (error.status === 401 || error.status === 403) {
    return { title: "This demo session is not authorized.", detail: "The website operator needs to check the server-side demo session configuration." };
  }
  return { title: "The assistant could not complete that request.", detail: `${error.message} Reload the conversation before continuing.` };
}

function CitationDetails({ citations }: { citations: Citation[] }) {
  if (citations.length === 0) return null;
  return <section className="citation-list" aria-label="Backend-provided sources">
    <h3>Sources returned by the backend</h3>
    <ol>{citations.map((citation) => <li key={citation.chunk_id}>
      <strong>{citation.source_name}</strong>
      {citation.section && <span>Section: {citation.section}</span>}
      {citation.page_number !== null && <span>Page: {citation.page_number}</span>}
      <span>Retrieval score: {citation.score.toFixed(2)}</span>
    </li>)}</ol>
  </section>;
}

function ResponseCards({ response }: { response: ChatResponse }) {
  return <div className="assistant-response-cards">
    {response.pending_action && <section className="proposal-card" aria-label="Reservation proposal for review">
      <Badge tone="terracotta">Proposal · review only</Badge>
      <h3>{response.pending_action.action === "create_reservation" ? "Proposed reservation" : "Proposed cancellation"}</h3>
      <dl>
        <div><dt>Action</dt><dd>{response.pending_action.action === "create_reservation" ? "Create reservation" : "Cancel reservation"}</dd></div>
        {response.pending_action.reservation && <>
          <div><dt>Date</dt><dd>{response.pending_action.reservation.date}</dd></div>
          <div><dt>Local time</dt><dd>{response.pending_action.reservation.local_time} ({response.pending_action.reservation.timezone})</dd></div>
          <div><dt>Party size</dt><dd>{response.pending_action.reservation.party_size}</dd></div>
        </>}
        {response.pending_action.reservation_code && <div><dt>Reservation reference</dt><dd>{response.pending_action.reservation_code}</dd></div>}
        <div><dt>Backend status</dt><dd>{response.pending_action.status}</dd></div>
        <div><dt>Expires</dt><dd>{response.pending_action.expires_at}</dd></div>
      </dl>
      <p>This is a backend proposal. This page has no confirm or reject control.</p>
    </section>}
    {response.handoff_state && <section className="handoff-card" aria-label="Backend handoff status">
      <Badge tone="olive">Human handoff</Badge>
      <p>Ticket reference: <strong>{response.handoff_state.ticket_reference}</strong></p>
      <p>Status: <strong>{response.handoff_state.status.replaceAll("_", " ")}</strong></p>
    </section>}
  </div>;
}

function MessageBubble({ turn }: { turn: Turn }) {
  const assistant = turn.role === "assistant";
  return <article className={`chat-turn ${assistant ? "assistant-turn" : "user-turn"}`} aria-label={assistant ? "Assistant response" : "Your message"}>
    <div className="turn-speaker">{assistant ? "Assistant" : "You"}</div>
    <p className="turn-text">{turn.message}</p>
    {assistant && <>
      {turn.response && <p className="language-note">Backend detected {turn.response.language === "hi" ? "Hindi" : "English"} from the message.</p>}
      <CitationDetails citations={turn.citations} />
      {turn.response && <ResponseCards response={turn.response} />}
    </>}
  </article>;
}

function historyTurn(message: HistoryMessage): Turn {
  return { id: message.id, role: message.role, message: message.message, citations: message.citations };
}

export function AssistantChat() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [draft, setDraft] = useState("");
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [sending, setSending] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [sendError, setSendError] = useState<{ title: string; detail: string } | null>(null);
  const [blockedDraft, setBlockedDraft] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const transcriptRef = useRef<HTMLOListElement>(null);
  const canSend = draft.trim().length > 0 && draft.length <= 4000 && !sending && draft.trim() !== blockedDraft;

  const loadHistory = useCallback(async () => {
    setLoadingHistory(true);
    setLoadError(null);
    try {
      const data = parseHistoryResponse(await assistantRequest<unknown>("history"));
      setTurns(data.messages.map(historyTurn));
    } catch (error) {
      const formatted = formatError(error);
      setLoadError(`${formatted.title} ${formatted.detail}`);
    } finally {
      setLoadingHistory(false);
    }
  }, []);

  useEffect(() => {
    const task = window.setTimeout(() => { void loadHistory(); }, 0);
    return () => window.clearTimeout(task);
  }, [loadHistory]);
  useEffect(() => {
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    transcriptRef.current?.scrollTo({ top: transcriptRef.current.scrollHeight, behavior: reduceMotion ? "auto" : "smooth" });
  }, [turns, sending]);

  async function sendMessage(message = draft) {
    const trimmed = message.trim();
    if (!trimmed || trimmed.length > 4000 || sending || trimmed === blockedDraft) return;
    setSending(true);
    setSendError(null);
    setNotice(null);
    try {
      const response = parseChatResponse(await assistantRequest<unknown>("chat", {
        method: "POST",
        body: JSON.stringify({ message: trimmed }),
      }));
      setTurns((current) => [
        ...current,
        { id: `${response.request_id}-user`, role: "user", message: trimmed, citations: [] },
        { id: `${response.request_id}-assistant`, role: "assistant", message: response.message, citations: response.citations, response },
      ]);
      setDraft("");
    } catch (error) {
      setBlockedDraft(trimmed);
      setSendError(formatError(error));
    } finally {
      setSending(false);
    }
  }

  return <section className="assistant-page" aria-labelledby="assistant-title">
    <header className="assistant-intro">
      <Badge tone="olive">Synthetic-data assistant demo</Badge>
      <h1 id="assistant-title">Ask the demo assistant.</h1>
      <p>Answers come from the configured FastAPI demo. The backend detects English or Hindi from your message; there is no language preference field.</p>
      <p className="assistant-scope-note"><strong>Shared demo scope:</strong> this prototype uses one server-configured synthetic session. Do not enter real personal, order, reservation, payment, health or allergy information.</p>
    </header>

    <div className="chat-panel">
      <div className="chat-panel-heading">
        <div><strong>Conversation</strong><span>Responses and sources are returned by FastAPI.</span></div>
        <Button type="button" variant="secondary" size="small" onClick={() => void loadHistory()} disabled={loadingHistory || sending}>Reload history</Button>
      </div>
      {loadError && <div className="chat-error" role="alert"><strong>Conversation unavailable</strong><p>{loadError}</p><Button type="button" variant="secondary" onClick={() => void loadHistory()} disabled={loadingHistory}>Try loading again</Button></div>}
      <ol className="chat-transcript" role="log" aria-label="Conversation history" aria-live="polite" aria-relevant="additions text" ref={transcriptRef}>
        {loadingHistory && turns.length === 0 && <li className="history-loading" role="status">Loading conversation history…</li>}
        {!loadingHistory && !loadError && turns.length === 0 && <li className="chat-empty">
          <h2>Start with a demo question</h2>
          <p>These prompts refer to information included in the project’s synthetic demo content.</p>
          <div className="suggestion-list">{suggestions.map((question) => <button type="button" key={question} onClick={() => { setDraft(question); void sendMessage(question); }} disabled={sending}>{question}</button>)}</div>
        </li>}
        {turns.map((turn) => <li key={turn.id}><MessageBubble turn={turn} /></li>)}
        {sending && <li className="typing-indicator" role="status"><span aria-hidden="true"><i /><i /><i /></span>Waiting for the FastAPI response…</li>}
      </ol>
      {sendError && <div className="chat-error" role="alert">
        <strong>{sendError.title}</strong><p>{sendError.detail}</p>
        <p>The composer is locked for this exact message to avoid an accidental duplicate. Edit or clear it before sending another request.</p>
        <Button type="button" variant="secondary" size="small" onClick={() => void loadHistory()} disabled={loadingHistory}>Reload history</Button>
      </div>}
      {notice && <p className="chat-inline-notice" role="status">{notice}</p>}
      <form className="chat-composer" onSubmit={(event) => { event.preventDefault(); void sendMessage(); }}>
        <label htmlFor="assistant-message">Your message</label>
        <div className="composer-row">
          <Input id="assistant-message" value={draft} onChange={(event) => { setDraft(event.target.value); setNotice(null); }} maxLength={4000} placeholder="Ask about the synthetic demo…" autoComplete="off" />
          <Button type="submit" disabled={!canSend}>{sending ? "Sending…" : "Send"}</Button>
        </div>
        <div className="composer-meta"><span>Plain text only · up to 4,000 characters</span><span>{draft.length}/4000</span></div>
        <p>Messages are sent to the configured demo backend. Assistant text is displayed as plain text; citations and supported status cards are separate.</p>
        {blockedDraft !== null && draft === blockedDraft && <Button type="button" variant="quiet" size="small" onClick={() => { setDraft(""); setBlockedDraft(null); setSendError(null); setNotice("Draft cleared. You can write a new message."); }}>Clear message</Button>}
      </form>
    </div>
  </section>;
}
