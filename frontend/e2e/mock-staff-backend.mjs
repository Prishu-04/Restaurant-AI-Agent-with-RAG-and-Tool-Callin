import { createServer } from "node:http";

const host = "127.0.0.1";
const port = 3140;
const staffId = "10000000-0000-4000-8000-000000000001";
const ticketId = "20000000-0000-4000-8000-000000000001";
const reservationId = "30000000-0000-4000-8000-000000000001";
const sessionToken = "phase6-session-token";
const csrfToken = "phase6-csrf-token";

const handoff = {
  id: ticketId,
  status: "open",
  reason: "customer_request",
  summary: "Please have a staff member review the demo request.",
  created_at: "2026-12-24T12:00:00Z",
  assigned_staff_id: null,
};
const reservation = {
  id: reservationId,
  reservation_code: "RSV-PHASE6",
  party_size: 3,
  starts_at: "2026-12-30T19:00:00Z",
  status: "confirmed",
};

function send(response, status, payload, extraHeaders = {}) {
  response.writeHead(status, {
    "cache-control": "no-store",
    "content-type": "application/json; charset=utf-8",
    "x-request-id": "phase6-mock-request",
    ...extraHeaders,
  });
  response.end(payload === null ? undefined : JSON.stringify(payload));
}

async function requestBody(request) {
  let body = "";
  for await (const chunk of request) body += chunk;
  return body ? JSON.parse(body) : {};
}

const server = createServer(async (request, response) => {
  const url = new URL(request.url ?? "/", `http://${host}:${port}`);
  if (url.pathname === "/healthz") return send(response, 200, { status: "ready" });
  if (!url.pathname.startsWith("/api/v1/staff")) return send(response, 404, { detail: "Not found" });

  if (url.pathname === "/api/v1/staff/session" && request.method === "POST") {
    const body = await requestBody(request);
    if (body.username !== "phase6.staff" || body.password !== "Phase6-Accessibility-Test!") {
      return send(response, 401, { detail: "Credentials not accepted" });
    }
    return send(response, 200, {
      staff_id: staffId,
      username: body.username,
      display_name: "Phase 6 Staff",
      role: "staff_operator",
      expires_at: "2026-12-25T00:00:00Z",
      csrf_token: csrfToken,
      request_id: "phase6-mock-request",
    }, { "set-cookie": `staff_session=${sessionToken}; Path=/api/v1/staff; HttpOnly; SameSite=Strict` });
  }

  const hasSession = request.headers.cookie?.includes(`staff_session=${sessionToken}`);
  const hasCsrf = request.headers["x-staff-csrf"] === csrfToken;
  if (!hasSession || !hasCsrf) return send(response, 401, { detail: "Staff session required" });

  if (url.pathname === "/api/v1/staff/session" && request.method === "GET") {
    return send(response, 200, {
      staff_id: staffId,
      username: "phase6.staff",
      display_name: "Phase 6 Staff",
      role: "staff_operator",
      expires_at: "2026-12-25T00:00:00Z",
      csrf_token: null,
      request_id: "phase6-mock-request",
    });
  }
  if (url.pathname === "/api/v1/staff/session" && request.method === "DELETE") {
    return send(response, 204, null, { "set-cookie": "staff_session=; Path=/api/v1/staff; Max-Age=0; HttpOnly; SameSite=Strict" });
  }
  if (url.pathname === "/api/v1/staff/overview") {
    return send(response, 200, {
      handoffs_open: 1,
      handoffs_in_progress: 0,
      handoffs_resolved: 2,
      reservations_confirmed: 1,
      reservations_cancelled: 0,
      request_id: "phase6-mock-request",
    });
  }
  if (url.pathname === "/api/v1/staff/handoffs" && request.method === "GET") {
    return send(response, 200, { items: [handoff], request_id: "phase6-mock-request" });
  }
  if (url.pathname === `/api/v1/staff/handoffs/${ticketId}` && request.method === "GET") {
    return send(response, 200, handoff);
  }
  if (url.pathname.startsWith(`/api/v1/staff/handoffs/${ticketId}/`) && request.method === "POST") {
    return send(response, 200, { ...handoff, status: url.pathname.endsWith("/resolve") ? "resolved" : "in_progress", assigned_staff_id: staffId });
  }
  if (url.pathname === "/api/v1/staff/reservations" && request.method === "GET") {
    return send(response, 200, { items: [reservation], request_id: "phase6-mock-request" });
  }
  if (url.pathname === `/api/v1/staff/reservations/${reservationId}` && request.method === "GET") {
    return send(response, 200, reservation);
  }
  if (url.pathname === "/api/v1/staff/activity" && request.method === "GET") {
    return send(response, 200, { items: [], request_id: "phase6-mock-request" });
  }
  return send(response, 404, { detail: "Not found" });
});

server.listen(port, host);
