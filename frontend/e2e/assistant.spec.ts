import { expect, test } from "@playwright/test";

const historyResponse = { request_id: "history-request", messages: [] };

test("assistant displays controlled FastAPI chat response, citation metadata and action review details", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.route("**/api/assistant/history", (route) => route.fulfill({ json: historyResponse }));
  let postedMessage: unknown;
  await page.route("**/api/assistant/chat", async (route) => {
    postedMessage = route.request().postDataJSON();
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        message: "Reservation requests need an explicit confirmation. <img src=x onerror=alert(1)>",
        language: "en",
        citations: [{ chunk_id: "source-1", source_name: "reservation-policy.md", section: "Confirmation", page_number: null, score: 0.91 }],
        request_id: "chat-request-1",
        pending_action: {
          id: "action-1", action: "create_reservation", status: "proposed", expires_at: "2027-01-05T08:00:00Z",
          reservation: { date: "2027-01-05", local_time: "19:00", timezone: "Asia/Kolkata", party_size: 4 }, reservation_code: null,
        },
        handoff_state: null,
      }),
    });
  });

  await page.goto("/assistant");
  await page.getByRole("button", { name: /reservation confirmation/i }).click();
  await expect.poll(() => postedMessage).toEqual({ message: "What does the demo say about reservation confirmation?" });
  await expect(page.getByText("reservation-policy.md")).toBeVisible();
  await expect(page.getByText("Section: Confirmation")).toBeVisible();
  await expect(page.getByRole("region", { name: "Reservation proposal for review" })).toContainText("19:00 (Asia/Kolkata)");
  await expect(page.getByRole("button", { name: /confirm|reject/i })).toHaveCount(0);
  await expect(page.locator(".assistant-turn img")).toHaveCount(0);
  await expect(page.locator(".assistant-turn")).toContainText("<img src=x onerror=alert(1)>");
  await expect(page.getByText("Backend detected English from the message.")).toBeVisible();
});

test("timeout leaves the draft intact, prevents blind duplicate send, and allows history recovery", async ({ page }) => {
  let historyCalls = 0;
  await page.route("**/api/assistant/history", async (route) => {
    historyCalls += 1;
    await route.fulfill({ json: historyResponse });
  });
  await page.route("**/api/assistant/chat", (route) => route.fulfill({
    status: 504,
    contentType: "application/json",
    body: JSON.stringify({ error: { code: "backend_timeout", message: "The assistant service did not respond in time." }, request_id: null }),
  }));
  await page.goto("/assistant");
  const input = page.getByRole("textbox", { name: "Your message" });
  await input.fill("Could the demo explain its limits?");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.locator(".chat-error[role='alert']").last()).toContainText("took too long");
  await expect(input).toHaveValue("Could the demo explain its limits?");
  await expect(page.getByRole("button", { name: "Send" })).toBeDisabled();
  await page.getByRole("button", { name: "Reload history" }).last().click();
  await expect.poll(() => historyCalls).toBe(2);
  await page.getByRole("button", { name: "Clear message" }).click();
  await expect(input).toHaveValue("");
});

test("offline history shows recovery instead of a fabricated conversation", async ({ page }) => {
  let attempts = 0;
  await page.route("**/api/assistant/history", async (route) => {
    attempts += 1;
    if (attempts === 1) {
      await route.abort("failed");
      return;
    }
    await route.fulfill({ json: historyResponse });
  });
  await page.goto("/assistant");
  await expect(page.locator(".chat-error[role='alert']").first()).toContainText("Conversation unavailable");
  await expect(page.getByText("Start with a demo question")).toHaveCount(0);
  await page.getByRole("button", { name: "Try loading again" }).click();
  await expect(page.getByText("Start with a demo question")).toBeVisible();
});
