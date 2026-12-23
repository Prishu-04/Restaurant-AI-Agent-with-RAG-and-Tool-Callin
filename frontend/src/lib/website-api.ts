export class WebsiteApiError extends Error {
  constructor(message: string, readonly status: number, readonly code: string) {
    super(message);
    this.name = "WebsiteApiError";
  }
}

export type MenuItem = {
  sku: string;
  name: string;
  description: string;
  price_minor: number;
  currency: string;
  category: string;
  is_available: boolean;
  allergens: string[];
  dietary_tags: string[];
};

export type MenuResponse = { categories: string[]; items: MenuItem[]; total: number; request_id: string };
export type OrderStatusResult = {
  order_code: string;
  status: "received" | "preparing" | "ready" | "completed" | "cancelled";
  estimated_ready_at: string | null;
  fulfillment_type: "pickup" | "delivery";
};
export type ReservationResult = {
  reservation_code: string;
  party_size: number;
  starts_at: string;
  status: "confirmed" | "cancelled" | "completed" | "no_show";
};
export type AvailabilityResult = { available: boolean };
export type ProposalResult = {
  id: string;
  action_type: "create_reservation" | "cancel_reservation";
  status: "proposed";
  expires_at: string;
};
export type ActionCard = {
  id: string;
  action: "create_reservation" | "cancel_reservation";
  status: string;
  expires_at: string;
  reservation: { date: string; local_time: string; timezone: string; party_size: number } | null;
  reservation_code: string | null;
};
export type ActionResponse = { action: ActionCard; request_id: string };
export type ConfirmResponse = { status: "confirmed" | "cancelled"; reservation_id: string; reservation_code: string | null; request_id: string };
export type HandoffResponse = { ticket_reference: string; status: "open" | "in_progress" | "resolved"; request_id: string };
export type ToolResponse<T> = { status: string; data: T };

function object(value: unknown): Record<string, unknown> | null {
  return value !== null && typeof value === "object" && !Array.isArray(value) ? value as Record<string, unknown> : null;
}

function fail(message: string): never { throw new Error(`Invalid backend response: ${message}`); }

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, {
      ...init,
      cache: "no-store",
      signal: AbortSignal.timeout(30_000),
      headers: { "content-type": "application/json", ...init?.headers },
    });
  } catch (error) {
    const timeout = error instanceof DOMException && error.name === "TimeoutError";
    throw new WebsiteApiError(timeout ? "The request timed out." : "The demo service could not be reached.", timeout ? 504 : 503, timeout ? "backend_timeout" : "backend_unavailable");
  }
  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const body = object(payload);
    const error = object(body?.error);
    throw new WebsiteApiError(
      typeof error?.message === "string" ? error.message : "The request could not be completed.",
      response.status,
      typeof error?.code === "string" ? error.code : "request_failed",
    );
  }
  return payload as T;
}

export function readMenuResponse(value: unknown): MenuResponse {
  const data = object(value);
  if (!data || !Array.isArray(data.items) || !Array.isArray(data.categories) || typeof data.total !== "number" || typeof data.request_id !== "string") fail("menu catalogue");
  const items = data.items.map((value): MenuItem => {
    const row = object(value);
    if (!row || typeof row.sku !== "string" || typeof row.name !== "string" || typeof row.description !== "string" || typeof row.price_minor !== "number" || typeof row.currency !== "string" || typeof row.category !== "string" || typeof row.is_available !== "boolean" || !Array.isArray(row.allergens) || !Array.isArray(row.dietary_tags)) fail("menu item");
    return { sku: row.sku, name: row.name, description: row.description, price_minor: row.price_minor, currency: row.currency, category: row.category, is_available: row.is_available, allergens: row.allergens.filter((tag): tag is string => typeof tag === "string"), dietary_tags: row.dietary_tags.filter((tag): tag is string => typeof tag === "string") };
  });
  return { categories: data.categories.filter((category): category is string => typeof category === "string"), items, total: data.total, request_id: data.request_id };
}

export async function getMenu(filters: { query?: string; category?: string }): Promise<MenuResponse> {
  const params = new URLSearchParams();
  if (filters.query?.trim()) params.set("query", filters.query.trim());
  if (filters.category) params.set("category", filters.category);
  const suffix = params.size ? `?${params.toString()}` : "";
  return readMenuResponse(await requestJson(`/api/menu${suffix}`));
}

async function callTool<T>(tool: "get_order_status" | "get_reservation" | "check_reservation_availability" | "propose_reservation" | "propose_reservation_cancellation", args: Record<string, unknown>): Promise<ToolResponse<T>> {
  const payload = await requestJson<unknown>(tool === "get_order_status" ? "/api/orders/lookup" : tool === "get_reservation" ? "/api/reservations/lookup" : tool === "check_reservation_availability" ? "/api/reservations/availability" : tool === "propose_reservation" ? "/api/reservations/proposals" : "/api/reservations/cancellation-proposals", {
    method: "POST",
    body: JSON.stringify({ arguments: args }),
  });
  const result = object(payload);
  const data = object(result?.data);
  if (!result || typeof result.status !== "string" || !data) fail("tool result");
  return { status: result.status, data: data as T };
}

export function lookupOrder(orderCode: string) {
  return callTool<OrderStatusResult>("get_order_status", { order_code: orderCode });
}

export function lookupReservation(reservationCode: string) {
  return callTool<ReservationResult>("get_reservation", { reservation_code: reservationCode });
}

export function checkAvailability(startsAt: string, partySize: number) {
  return callTool<AvailabilityResult>("check_reservation_availability", { starts_at: startsAt, party_size: partySize });
}

export function proposeReservation(startsAt: string, partySize: number, idempotencyKey: string) {
  return callTool<ProposalResult>("propose_reservation", { starts_at: startsAt, party_size: partySize, idempotency_key: idempotencyKey });
}

export function proposeReservationCancellation(reservationCode: string, idempotencyKey: string) {
  return callTool<ProposalResult>("propose_reservation_cancellation", { reservation_code: reservationCode, idempotency_key: idempotencyKey });
}

export async function getAction(actionId: string): Promise<ActionResponse> {
  const payload: unknown = await requestJson(`/api/reservations/actions/${encodeURIComponent(actionId)}`);
  const row = object(payload);
  const action = object(row?.action);
  if (!row || !action || typeof row.request_id !== "string" || typeof action.id !== "string" || (action.action !== "create_reservation" && action.action !== "cancel_reservation") || typeof action.status !== "string" || typeof action.expires_at !== "string") fail("reservation action");
  let reservation: ActionCard["reservation"] = null;
  if (action.reservation !== null && action.reservation !== undefined) {
    const details = object(action.reservation);
    if (!details || typeof details.date !== "string" || typeof details.local_time !== "string" || typeof details.timezone !== "string" || typeof details.party_size !== "number") fail("reservation details");
    reservation = { date: details.date, local_time: details.local_time, timezone: details.timezone, party_size: details.party_size };
  }
  return { action: { id: action.id, action: action.action, status: action.status, expires_at: action.expires_at, reservation, reservation_code: typeof action.reservation_code === "string" ? action.reservation_code : null }, request_id: row.request_id };
}

export async function confirmAction(actionId: string): Promise<ConfirmResponse> {
  const payload: unknown = await requestJson(`/api/reservations/actions/${encodeURIComponent(actionId)}/confirm`, { method: "POST" });
  const row = object(payload);
  if (!row || (row.status !== "confirmed" && row.status !== "cancelled") || typeof row.reservation_id !== "string" || typeof row.request_id !== "string") fail("confirmation result");
  return { status: row.status, reservation_id: row.reservation_id, reservation_code: typeof row.reservation_code === "string" ? row.reservation_code : null, request_id: row.request_id };
}

export async function rejectAction(actionId: string): Promise<void> {
  await requestJson<void>(`/api/reservations/actions/${encodeURIComponent(actionId)}/reject`, { method: "POST" });
}

export async function createHandoff(reason: "customer_request" | "allergy_question" | "service_issue" | "other", summary: string): Promise<HandoffResponse> {
  const payload: unknown = await requestJson("/api/handoffs", { method: "POST", body: JSON.stringify({ reason, summary }) });
  const row = object(payload);
  if (!row || typeof row.ticket_reference !== "string" || typeof row.request_id !== "string" || !["open", "in_progress", "resolved"].includes(String(row.status))) fail("handoff response");
  return { ticket_reference: row.ticket_reference, status: row.status as HandoffResponse["status"], request_id: row.request_id };
}
