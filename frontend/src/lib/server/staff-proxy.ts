import "server-only";

const SESSION_COOKIE = "staff_session";
const CSRF_COOKIE = "staff_csrf";
const MAX_BODY_BYTES = 16 * 1024;
const TIMEOUT_MS = 15_000;

const paths = {
  session: "/api/v1/staff/session",
  overview: "/api/v1/staff/overview",
  handoffs: "/api/v1/staff/handoffs",
  reservations: "/api/v1/staff/reservations",
  activity: "/api/v1/staff/activity",
} as const;

function response(status: number, code: string, message: string) {
  return Response.json({ error: { code, message }, request_id: null }, { status, headers: { "cache-control": "no-store" } });
}

function backendBase() {
  const value = process.env.BACKEND_API_BASE_URL?.trim().replace(/\/$/, "");
  if (!value) return null;
  try {
    const parsed = new URL(value);
    return parsed.protocol === "https:" || parsed.protocol === "http:" ? parsed : null;
  } catch {
    return null;
  }
}

function cookieValue(request: Request, name: string) {
  const entry = request.headers.get("cookie")?.split(";").map((item) => item.trim()).find((item) => item.startsWith(`${name}=`));
  if (!entry) return "";
  try { return decodeURIComponent(entry.slice(name.length + 1)); }
  catch { return ""; }
}

function csrfOriginValid(request: Request) {
  return request.headers.get("origin") === new URL(request.url).origin;
}

async function boundedBody(request: Request) {
  if (!request.headers.get("content-type")?.toLowerCase().startsWith("application/json")) return null;
  const declaredLength = Number(request.headers.get("content-length") ?? 0);
  if (declaredLength > MAX_BODY_BYTES) return null;
  if (!request.body) return new Uint8Array();
  const reader = request.body.getReader();
  const chunks: Uint8Array[] = [];
  let size = 0;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.byteLength;
    if (size > MAX_BODY_BYTES) {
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

async function boundedResponse(upstream: Response) {
  const declaredLength = Number(upstream.headers.get("content-length") ?? 0);
  if (declaredLength > 1024 * 1024) return null;
  if (!upstream.body) return new Uint8Array();
  const reader = upstream.body.getReader();
  const chunks: Uint8Array[] = [];
  let size = 0;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.byteLength;
    if (size > 1024 * 1024) {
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

function browserCookie(name: string, value: string, maxAge: number) {
  const secure = process.env.NODE_ENV === "production" ? "; Secure" : "";
  return `${name}=${encodeURIComponent(value)}; Path=/; Max-Age=${maxAge}; HttpOnly; SameSite=Strict${secure}`;
}

export async function staffBackendRequest(request: Request, method: "GET" | "POST" | "DELETE", path: string) {
  const base = backendBase();
  if (!base) return response(503, "staff_backend_unavailable", "Staff service is not configured.");
  if (method !== "GET" && !csrfOriginValid(request)) return response(403, "csrf_origin_invalid", "The request origin is not allowed.");

  let body: Uint8Array | undefined;
  if (method === "POST") {
    const bounded = await boundedBody(request);
    if (!bounded) return response(400, "invalid_request", "A bounded JSON request is required.");
    body = bounded;
  }
  const sessionToken = cookieValue(request, SESSION_COOKIE);
  const csrfToken = cookieValue(request, CSRF_COOKIE);
  try {
    const upstream = await fetch(new URL(path, base), {
      method,
      headers: {
        accept: "application/json",
        ...(body ? { "content-type": "application/json" } : {}),
        ...(sessionToken ? { cookie: `${SESSION_COOKIE}=${sessionToken}` } : {}),
        ...(csrfToken ? { "x-staff-csrf": csrfToken } : {}),
      },
      ...(body ? { body: Buffer.from(body) } : {}),
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    const data = await boundedResponse(upstream);
    if (!data) return response(502, "staff_response_too_large", "Staff response exceeded the allowed size.");
    const headers = new Headers({ "cache-control": "no-store" });
    const contentType = upstream.headers.get("content-type");
    const requestId = upstream.headers.get("x-request-id");
    if (contentType) headers.set("content-type", contentType);
    if (requestId) headers.set("x-request-id", requestId);

    if (path === paths.session && method === "POST" && upstream.ok) {
      const payload: unknown = JSON.parse(new TextDecoder().decode(data));
      if (!payload || typeof payload !== "object" || !("csrf_token" in payload) || typeof payload.csrf_token !== "string") {
        return response(502, "staff_session_invalid", "The staff service returned an invalid session response.");
      }
      const setCookie = upstream.headers.get("set-cookie") ?? "";
      const token = /(?:^|[,\s])staff_session=([^;,\s]+)/.exec(setCookie)?.[1];
      if (!token) return response(502, "staff_session_invalid", "The staff service did not establish a session.");
      headers.append("set-cookie", browserCookie(SESSION_COOKIE, token, 8 * 60 * 60));
      headers.append("set-cookie", browserCookie(CSRF_COOKIE, payload.csrf_token, 8 * 60 * 60));
      const safePayload = { ...payload, csrf_token: undefined };
      return new Response(JSON.stringify(safePayload), { status: upstream.status, headers });
    }

    if (path === paths.session && method === "DELETE") {
      const secure = process.env.NODE_ENV === "production" ? "; Secure" : "";
      headers.append("set-cookie", `${SESSION_COOKIE}=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict${secure}`);
      headers.append("set-cookie", `${CSRF_COOKIE}=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict${secure}`);
      return new Response(null, { status: upstream.status, headers });
    }
    return new Response(data, { status: upstream.status, headers });
  } catch {
    return response(503, "staff_backend_unavailable", "The staff service could not be reached.");
  }
}

export function staffPath(key: keyof typeof paths) {
  return paths[key];
}

export function handoffPath(id: string, action?: "assign" | "resolve") {
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(id)) return null;
  return `${paths.handoffs}/${id}${action ? `/${action}` : ""}`;
}

export function reservationPath(id: string) {
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(id)) return null;
  return `${paths.reservations}/${id}`;
}
