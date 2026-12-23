import { NextResponse } from "next/server";

const MAX_REQUEST_BYTES = 16 * 1024;
const MAX_RESPONSE_BYTES = 1024 * 1024;
const UPSTREAM_TIMEOUT_MS = 25_000;
const actionIdPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

function errorResponse(status: number, code: string, message: string) {
  return NextResponse.json(
    { error: { code, message }, request_id: null },
    { status, headers: { "cache-control": "no-store" } },
  );
}

function settings(requireAuth = true) {
  const baseUrl = process.env.BACKEND_API_BASE_URL?.trim().replace(/\/$/, "");
  const token = process.env.DEMO_API_TOKEN;
  const sessionId = process.env.DEMO_SESSION_ID;
  if (!baseUrl || (requireAuth && (!token || !sessionId))) return null;
  try {
    const parsed = new URL(baseUrl);
    if (parsed.protocol !== "http:" && parsed.protocol !== "https:") return null;
  } catch {
    return null;
  }
  return { baseUrl, token, sessionId };
}

async function readBoundedBody(request: Request): Promise<Uint8Array | null> {
  const declaredLength = Number(request.headers.get("content-length") ?? 0);
  if (declaredLength > MAX_REQUEST_BYTES) return null;
  if (!request.body) return new Uint8Array();
  const reader = request.body.getReader();
  const chunks: Uint8Array[] = [];
  let size = 0;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.byteLength;
    if (size > MAX_REQUEST_BYTES) {
      await reader.cancel();
      return null;
    }
    chunks.push(value);
  }
  const body = new Uint8Array(size);
  let offset = 0;
  for (const chunk of chunks) {
    body.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return body;
}

async function readBoundedResponse(response: Response): Promise<Uint8Array | null> {
  const declaredLength = Number(response.headers.get("content-length") ?? 0);
  if (declaredLength > MAX_RESPONSE_BYTES) return null;
  if (!response.body) return new Uint8Array();
  const reader = response.body.getReader();
  const chunks: Uint8Array[] = [];
  let size = 0;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.byteLength;
    if (size > MAX_RESPONSE_BYTES) {
      await reader.cancel();
      return null;
    }
    chunks.push(value);
  }
  const body = new Uint8Array(size);
  let offset = 0;
  for (const chunk of chunks) {
    body.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return body;
}

type Operation =
  | "chat"
  | "history"
  | "menu"
  | "order"
  | "reservation"
  | "availability"
  | "reservationProposal"
  | "reservationCancellationProposal"
  | "actionStatus"
  | "confirmAction"
  | "rejectAction"
  | "handoff";

const operations: Record<Exclude<Operation, "actionStatus" | "confirmAction" | "rejectAction">, { method: "GET" | "POST"; path: string; auth: boolean; json: boolean }> = {
  chat: { method: "POST", path: "/api/v1/chat", auth: true, json: true },
  history: { method: "GET", path: "/api/v1/sessions/history?limit=100", auth: true, json: false },
  menu: { method: "GET", path: "/api/v1/menu", auth: false, json: false },
  order: { method: "POST", path: "/api/v1/tools/get_order_status", auth: true, json: true },
  reservation: { method: "POST", path: "/api/v1/tools/get_reservation", auth: true, json: true },
  availability: { method: "POST", path: "/api/v1/tools/check_reservation_availability", auth: true, json: true },
  reservationProposal: { method: "POST", path: "/api/v1/tools/propose_reservation", auth: true, json: true },
  reservationCancellationProposal: { method: "POST", path: "/api/v1/tools/propose_reservation_cancellation", auth: true, json: true },
  handoff: { method: "POST", path: "/api/v1/handoffs", auth: true, json: true },
};

export async function proxyToFastAPI(request: Request, operation: Operation, actionId?: string) {
  const actionOperation = operation === "actionStatus" || operation === "confirmAction" || operation === "rejectAction";
  if (actionOperation && (!actionId || !actionIdPattern.test(actionId))) {
    return errorResponse(400, "invalid_action_id", "The action reference is invalid.");
  }
  const actionSettings = actionOperation
    ? {
        method: operation === "actionStatus" ? "GET" as const : "POST" as const,
        path: `/api/v1/actions/${actionId}${operation === "confirmAction" ? "/confirm" : operation === "rejectAction" ? "/reject" : ""}`,
        auth: true,
        json: false,
      }
    : null;
  const endpoint = actionSettings ?? operations[operation as keyof typeof operations];
  if (request.method !== endpoint.method) {
    return errorResponse(405, "method_not_allowed", "This method is not supported for this operation.");
  }

  const config = settings(endpoint.auth);
  if (!config) {
    return errorResponse(
      503,
      "assistant_transport_not_configured",
      "The demo backend is not configured for this website.",
    );
  }

  let body: Uint8Array | undefined;
  if (endpoint.json) {
    if (!request.headers.get("content-type")?.toLowerCase().startsWith("application/json")) {
      return errorResponse(415, "unsupported_media_type", "A JSON request is required.");
    }
    const bounded = await readBoundedBody(request);
    if (!bounded) return errorResponse(413, "request_too_large", "The message is too large.");
    body = bounded;
  }

  const upstreamUrl = new URL(endpoint.path, config.baseUrl);
  if (operation === "menu") {
    const incoming = new URL(request.url);
    for (const name of ["query", "category", "dietary_tag", "limit"]) {
      const value = incoming.searchParams.get(name);
      if (value !== null) upstreamUrl.searchParams.set(name, value);
    }
  }

  try {
    const upstream = await fetch(upstreamUrl, {
      method: endpoint.method,
      headers: {
        accept: "application/json",
        ...(endpoint.auth && config.token && config.sessionId ? {
          authorization: `Bearer ${config.token}`,
          "x-demo-session-id": config.sessionId,
        } : {}),
        ...(body ? { "content-type": "application/json" } : {}),
      },
      ...(body ? { body: Buffer.from(body) } : {}),
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(UPSTREAM_TIMEOUT_MS),
    });
    const responseBody = await readBoundedResponse(upstream);
    if (!responseBody) {
      return errorResponse(502, "upstream_response_too_large", "The assistant response was too large.");
    }
    const headers = new Headers({ "cache-control": "no-store" });
    const contentType = upstream.headers.get("content-type");
    const requestId = upstream.headers.get("x-request-id");
    if (contentType) headers.set("content-type", contentType);
    if (requestId) headers.set("x-request-id", requestId);
    return new Response(Buffer.from(responseBody), { status: upstream.status, headers });
  } catch (error) {
    const timedOut = error instanceof DOMException && error.name === "TimeoutError";
    return errorResponse(
      timedOut ? 504 : 503,
      timedOut ? "backend_timeout" : "backend_unavailable",
      timedOut
        ? "The assistant service did not respond in time."
        : "The assistant service is temporarily unavailable.",
    );
  }
}
