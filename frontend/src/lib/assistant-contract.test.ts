import { describe, expect, it } from "vitest";
import { AssistantApiError, assistantRequest, parseChatResponse, parseCitations, parseHistoryResponse } from "./assistant-contract";

const citation = {
  chunk_id: "00000000-0000-0000-0000-000000000010",
  source_name: "reservation-policy.md",
  section: "Confirming a reservation",
  page_number: null,
  score: 0.91,
};

describe("FastAPI assistant DTO mapping", () => {
  it("keeps citations and supported proposal details from the response", () => {
    const response = parseChatResponse({
      message: "A reservation is created after confirmation.",
      language: "en",
      citations: [citation],
      request_id: "request-1",
      pending_action: {
        id: "action-1",
        action: "create_reservation",
        status: "proposed",
        expires_at: "2027-01-05T08:00:00Z",
        reservation: { date: "2027-01-05", local_time: "19:00", timezone: "Asia/Kolkata", party_size: 4 },
        reservation_code: null,
      },
      handoff_state: null,
    });

    expect(response.language).toBe("en");
    expect(response.citations).toEqual([citation]);
    expect(response.pending_action?.reservation).toEqual({
      date: "2027-01-05", local_time: "19:00", timezone: "Asia/Kolkata", party_size: 4,
    });
    expect(response.handoff_state).toBeNull();
  });

  it("uses history citations and silently drops unknown citation or action variants", () => {
    const history = parseHistoryResponse({
      request_id: "request-2",
      messages: [{
        id: "message-1", role: "assistant", message: "Namaste", created_at: "2026-12-24T00:00:00Z",
        citations: [citation, { source_name: "not a citation" }], pending_action_id: null,
      }, { id: "message-2", role: "system", message: "ignored", created_at: "now", citations: [], pending_action_id: null }],
    });
    const unsupported = parseChatResponse({
      message: "A response", language: "hi", citations: [null], request_id: "request-3",
      pending_action: { id: "action-x", action: "delete_customer", status: "proposed" },
      handoff_state: { ticket_reference: "ticket-x", status: "queued" },
    });

    expect(history.messages).toHaveLength(1);
    expect(history.messages[0].citations).toEqual([citation]);
    expect(unsupported.language).toBe("hi");
    expect(unsupported.citations).toEqual([]);
    expect(unsupported.pending_action).toBeNull();
    expect(unsupported.handoff_state).toBeNull();
    expect(parseCitations({})).toEqual([]);
  });

  it("rejects a chat response with an unsupported language", () => {
    expect(() => parseChatResponse({ message: "Hi", language: "fr", request_id: "x" })).toThrow(/language/);
  });

  it("maps offline transport and API rate-limit failures into typed errors", async () => {
    const originalFetch = globalThis.fetch;
    try {
      globalThis.fetch = async () => { throw new TypeError("offline"); };
      await expect(assistantRequest("history")).rejects.toMatchObject<Partial<AssistantApiError>>({
        status: 503,
        code: "backend_unavailable",
      });

      globalThis.fetch = async () => new Response(JSON.stringify({
        error: { code: "rate_limited", message: "Slow down." }, request_id: "request-4",
      }), { status: 429, headers: { "content-type": "application/json" } });
      await expect(assistantRequest("history")).rejects.toMatchObject<Partial<AssistantApiError>>({
        status: 429,
        code: "rate_limited",
        requestId: "request-4",
      });
    } finally {
      globalThis.fetch = originalFetch;
    }
  });
});
