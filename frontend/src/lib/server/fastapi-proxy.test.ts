import { afterEach, describe, expect, it, vi } from "vitest";
import { proxyToFastAPI } from "./fastapi-proxy";

const originalFetch = globalThis.fetch;

afterEach(() => {
  vi.unstubAllEnvs();
  globalThis.fetch = originalFetch;
  vi.restoreAllMocks();
});

function configure() {
  vi.stubEnv("BACKEND_API_BASE_URL", "http://fastapi.test/");
  vi.stubEnv("DEMO_API_TOKEN", "test-server-secret-never-return-this");
  vi.stubEnv("DEMO_SESSION_ID", "50000000-0000-4000-8000-000000000001");
}

describe("same-origin FastAPI proxy", () => {
  it("forwards only the documented chat request and server-held auth, then preserves response DTO", async () => {
    configure();
    const upstreamPayload = JSON.stringify({
      message: "The demo is synthetic.", language: "en", citations: [], request_id: "api-request-1",
      pending_action: null, handoff_state: null,
    });
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      void input;
      void init;
      return new Response(upstreamPayload, {
        status: 200,
        headers: { "content-type": "application/json", "x-request-id": "api-request-1", "set-cookie": "private=secret" },
      });
    });
    globalThis.fetch = fetchMock as typeof fetch;

    const response = await proxyToFastAPI(new Request("http://website.test/api/assistant/chat", {
      method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({ message: "Is the demo synthetic?" }),
    }), "chat");
    const forwarded = fetchMock.mock.calls[0][1];
    const headers = new Headers(forwarded?.headers);

    expect(String(fetchMock.mock.calls[0][0])).toBe("http://fastapi.test/api/v1/chat");
    expect(headers.get("authorization")).toBe("Bearer test-server-secret-never-return-this");
    expect(headers.get("x-demo-session-id")).toBe("50000000-0000-4000-8000-000000000001");
    expect(new TextDecoder().decode(forwarded?.body as Uint8Array)).toBe(JSON.stringify({ message: "Is the demo synthetic?" }));
    expect(response.status).toBe(200);
    expect(response.headers.get("x-request-id")).toBe("api-request-1");
    expect(response.headers.get("set-cookie")).toBeNull();
    expect(await response.json()).toEqual(JSON.parse(upstreamPayload));
  });

  it("fails closed when demo credentials are missing and rejects oversized bodies", async () => {
    vi.stubEnv("BACKEND_API_BASE_URL", "http://fastapi.test");
    vi.stubEnv("DEMO_API_TOKEN", "");
    vi.stubEnv("DEMO_SESSION_ID", "");
    const unconfigured = await proxyToFastAPI(new Request("http://website.test/api/assistant/history"), "history");
    expect(unconfigured.status).toBe(503);
    expect((await unconfigured.json()).error.code).toBe("assistant_transport_not_configured");

    configure();
    const huge = "x".repeat(16 * 1024 + 1);
    const oversized = await proxyToFastAPI(new Request("http://website.test/api/assistant/chat", {
      method: "POST", headers: { "content-type": "application/json" }, body: huge,
    }), "chat");
    expect(oversized.status).toBe(413);
  });

  it("maps upstream timeout to a safe 504 error envelope", async () => {
    configure();
    globalThis.fetch = vi.fn(async () => { throw new DOMException("deadline", "TimeoutError"); }) as typeof fetch;
    const response = await proxyToFastAPI(new Request("http://website.test/api/assistant/history"), "history");
    expect(response.status).toBe(504);
    expect(await response.json()).toMatchObject({ error: { code: "backend_timeout" } });
  });

  it("exposes only the public menu read without demo credentials and forwards allow-listed filters", async () => {
    vi.stubEnv("BACKEND_API_BASE_URL", "http://fastapi.test");
    vi.stubEnv("DEMO_API_TOKEN", "");
    vi.stubEnv("DEMO_SESSION_ID", "");
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      void input;
      void init;
      return new Response(JSON.stringify({
      categories: [], items: [], total: 0, request_id: "menu-request",
      }), { status: 200, headers: { "content-type": "application/json" } });
    });
    globalThis.fetch = fetchMock as typeof fetch;
    const response = await proxyToFastAPI(new Request("http://website.test/api/menu?category=Bowls&secret=ignored"), "menu");
    const [url, init] = fetchMock.mock.calls[0];
    const headers = new Headers(init?.headers);

    expect(String(url)).toBe("http://fastapi.test/api/v1/menu?category=Bowls");
    expect(headers.has("authorization")).toBe(false);
    expect(headers.has("x-demo-session-id")).toBe(false);
    expect(response.status).toBe(200);
  });

  it("forwards reservation confirmation only to the owned action endpoint", async () => {
    configure();
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      void input;
      void init;
      return new Response(JSON.stringify({
      status: "confirmed", reservation_id: "reservation-1", reservation_code: "RSV-DEMO", request_id: "confirm-request",
      }), { status: 200, headers: { "content-type": "application/json" } });
    });
    globalThis.fetch = fetchMock as typeof fetch;
    const actionId = "00000000-0000-4000-8000-000000000001";
    const response = await proxyToFastAPI(new Request("http://website.test/api/reservations/actions/id/confirm", { method: "POST" }), "confirmAction", actionId);
    expect(String(fetchMock.mock.calls[0][0])).toBe(`http://fastapi.test/api/v1/actions/${actionId}/confirm`);
    expect(response.status).toBe(200);
  });
});
