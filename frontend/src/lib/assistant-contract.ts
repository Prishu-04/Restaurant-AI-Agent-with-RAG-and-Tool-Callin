export type Citation = {
  chunk_id: string;
  source_name: string;
  section: string | null;
  page_number: number | null;
  score: number;
};

export type ReservationActionDetails = {
  date: string;
  local_time: string;
  timezone: string;
  party_size: number;
};

export type PendingAction = {
  id: string;
  action: "create_reservation" | "cancel_reservation";
  status: string;
  expires_at: string;
  reservation: ReservationActionDetails | null;
  reservation_code: string | null;
};

export type HandoffState = {
  ticket_reference: string;
  status: "open" | "in_progress" | "resolved";
};

export type ChatResponse = {
  message: string;
  language: "en" | "hi";
  citations: Citation[];
  request_id: string;
  pending_action: PendingAction | null;
  handoff_state: HandoffState | null;
};

export type HistoryMessage = {
  id: string;
  role: "user" | "assistant";
  message: string;
  created_at: string;
  citations: Citation[];
  pending_action_id: string | null;
};

export type HistoryResponse = {
  messages: HistoryMessage[];
  request_id: string;
};

export type ApiErrorBody = {
  error: { code: string; message: string };
  request_id: string | null;
};

export class AssistantApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code: string,
    readonly requestId: string | null = null,
  ) {
    super(message);
    this.name = "AssistantApiError";
  }
}

function objectValue(value: unknown): Record<string, unknown> | null {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function requiredString(value: unknown, name: string): string {
  if (typeof value !== "string") throw new Error(`Invalid assistant response: ${name}`);
  return value;
}

function parseCitation(value: unknown): Citation | null {
  const item = objectValue(value);
  if (!item || typeof item.score !== "number") return null;
  if (typeof item.section !== "string" && item.section !== null) return null;
  if (typeof item.page_number !== "number" && item.page_number !== null) return null;
  if (typeof item.chunk_id !== "string" || typeof item.source_name !== "string") return null;
  return {
    chunk_id: item.chunk_id,
    source_name: item.source_name,
    section: item.section,
    page_number: item.page_number,
    score: item.score,
  };
}

export function parseCitations(value: unknown): Citation[] {
  return Array.isArray(value)
    ? value.map(parseCitation).filter((citation): citation is Citation => citation !== null)
    : [];
}

export function parseChatResponse(value: unknown): ChatResponse {
  const row = objectValue(value);
  if (!row) throw new Error("Invalid assistant response.");
  if (row.language !== "en" && row.language !== "hi") throw new Error("Invalid assistant language.");
  const pendingAction = parsePendingAction(row.pending_action);
  const handoffState = parseHandoffState(row.handoff_state);
  return {
    message: requiredString(row.message, "message"),
    language: row.language,
    citations: parseCitations(row.citations),
    request_id: requiredString(row.request_id, "request_id"),
    pending_action: pendingAction,
    handoff_state: handoffState,
  };
}

export function parsePendingAction(value: unknown): PendingAction | null {
  if (value === null || value === undefined) return null;
  const row = objectValue(value);
  if (!row || (row.action !== "create_reservation" && row.action !== "cancel_reservation")) return null;
  let reservation: ReservationActionDetails | null = null;
  if (row.reservation !== null && row.reservation !== undefined) {
    const details = objectValue(row.reservation);
    if (!details || typeof details.party_size !== "number") return null;
    reservation = {
      date: requiredString(details.date, "reservation.date"),
      local_time: requiredString(details.local_time, "reservation.local_time"),
      timezone: requiredString(details.timezone, "reservation.timezone"),
      party_size: details.party_size,
    };
  }
  return {
    id: requiredString(row.id, "pending_action.id"),
    action: row.action,
    status: requiredString(row.status, "pending_action.status"),
    expires_at: requiredString(row.expires_at, "pending_action.expires_at"),
    reservation,
    reservation_code: typeof row.reservation_code === "string" ? row.reservation_code : null,
  };
}

export function parseHandoffState(value: unknown): HandoffState | null {
  if (value === null || value === undefined) return null;
  const row = objectValue(value);
  if (!row || !["open", "in_progress", "resolved"].includes(String(row.status))) return null;
  return {
    ticket_reference: requiredString(row.ticket_reference, "handoff.ticket_reference"),
    status: row.status as HandoffState["status"],
  };
}

export function parseHistoryResponse(value: unknown): HistoryResponse {
  const row = objectValue(value);
  if (!row || !Array.isArray(row.messages)) throw new Error("Invalid conversation history.");
  const messages = row.messages.flatMap((item): HistoryMessage[] => {
    const message = objectValue(item);
    if (!message || (message.role !== "user" && message.role !== "assistant")) return [];
    try {
      return [{
        id: requiredString(message.id, "history.id"),
        role: message.role,
        message: requiredString(message.message, "history.message"),
        created_at: requiredString(message.created_at, "history.created_at"),
        citations: parseCitations(message.citations),
        pending_action_id: typeof message.pending_action_id === "string" ? message.pending_action_id : null,
      }];
    } catch {
      return [];
    }
  });
  return { messages, request_id: requiredString(row.request_id, "history.request_id") };
}

export async function assistantRequest<T>(path: "chat" | "history", init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/assistant/${path}`, {
      ...init,
      cache: "no-store",
      signal: AbortSignal.timeout(30_000),
      headers: { "content-type": "application/json", ...init?.headers },
    });
  } catch (error) {
    const timedOut = error instanceof DOMException && error.name === "TimeoutError";
    throw new AssistantApiError(
      timedOut ? "The assistant took too long to respond." : "The assistant service could not be reached.",
      timedOut ? 504 : 503,
      timedOut ? "backend_timeout" : "backend_unavailable",
    );
  }

  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const body = objectValue(payload) as ApiErrorBody | null;
    throw new AssistantApiError(
      body?.error?.message ?? "The assistant could not complete that request.",
      response.status,
      body?.error?.code ?? "request_failed",
      body?.request_id ?? null,
    );
  }
  return payload as T;
}

export function isSupportedToolStatus(value: unknown): value is HandoffState["status"] {
  return value === "open" || value === "in_progress" || value === "resolved";
}
