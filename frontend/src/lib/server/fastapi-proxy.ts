import { NextResponse } from "next/server";

const MAX_REQUEST_BYTES = 16 * 1024;
const MAX_RESPONSE_BYTES = 1024 * 1024;
const UPSTREAM_TIMEOUT_MS = 25_000;

function errorResponse(status: number, code: string, message: string) {
  return NextResponse.json(
    { error: { code, message }, request_id: null },
    { status, headers: { "cache-control": "no-store" } },
  );
}

function settings() {
  const baseUrl = process.env.BACKEND_API_BASE_URL?.trim().replace(/\/$/, "");
  const token = process.env.DEMO_API_TOKEN;
  const sessionId = process.env.DEMO_SESSION_ID;
  if (!baseUrl || !token || !sessionId) return null;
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

export async function proxyToFastAPI(request: Request, endpoint: "chat" | "history") {
  const config = settings();
  if (!config) {
    return errorResponse(
      503,
      "assistant_transport_not_configured",
      "The assistant service is not configured for this website.",
    );
  }

  let body: Uint8Array | undefined;
  if (request.method === "POST") {
    if (!request.headers.get("content-type")?.toLowerCase().startsWith("application/json")) {
      return errorResponse(415, "unsupported_media_type", "A JSON request is required.");
    }
    const bounded = await readBoundedBody(request);
    if (!bounded) return errorResponse(413, "request_too_large", "The message is too large.");
    body = bounded;
  }

  const url = endpoint === "chat"
    ? `${config.baseUrl}/api/v1/chat`
    : `${config.baseUrl}/api/v1/sessions/history?limit=100`;

  try {
    const upstream = await fetch(url, {
      method: request.method,
      headers: {
        authorization: `Bearer ${config.token}`,
        "x-demo-session-id": config.sessionId,
        accept: "application/json",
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
