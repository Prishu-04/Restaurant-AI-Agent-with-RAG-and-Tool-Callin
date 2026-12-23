import { expect, test } from "@playwright/test";

const proposalId = "00000000-0000-4000-8000-000000000321";
const proposedAction = {
  id: proposalId,
  action: "create_reservation",
  status: "proposed",
  expires_at: "2027-01-01T12:00:00Z",
  reservation: { date: "2027-01-01", local_time: "19:00", timezone: "Asia/Kolkata", party_size: 2 },
  reservation_code: null,
};

test("menu displays only backend facts and labels empty metadata as unspecified", async ({ page }) => {
  let menuRequests = 0;
  await page.route("**/api/menu**", async (route) => {
    menuRequests += 1;
    await route.fulfill({ json: {
      categories: ["Bowls", "Drinks"],
      total: 1,
      request_id: "menu-request",
      items: [{ sku: "BOWL-001", name: "Paneer Bowl", description: "Backend description", price_minor: 12900, currency: "INR", category: "Bowls", is_available: true, allergens: [], dietary_tags: ["vegetarian"] }],
    } });
  });
  await page.goto("/menu");
  await expect(page.getByRole("heading", { name: "Paneer Bowl" })).toBeVisible();
  await expect(page.getByText("₹129.00")).toBeVisible();
  await expect(page.getByText("Not specified")).toBeVisible();
  await expect(page.getByText("vegetarian")).toBeVisible();
  await expect(page.getByText("Available")).toBeVisible();
  await expect(page.getByText(/synthetic demonstration data/i)).toBeVisible();
  await page.getByRole("button", { name: "Apply filters" }).click();
  await expect.poll(() => menuRequests).toBe(2);
});

test("order details render only for an owner-scoped successful lookup", async ({ page }) => {
  await page.route("**/api/orders/lookup", async (route) => {
    const body = route.request().postDataJSON() as { arguments: { order_code: string } };
    if (body.arguments.order_code === "ORD-DEMO-1") {
      await route.fulfill({ json: { status: "ok", data: { order_code: "ORD-DEMO-1", status: "preparing", estimated_ready_at: null, fulfillment_type: "pickup" } } });
    } else {
      await route.fulfill({ status: 404, contentType: "application/json", body: JSON.stringify({ error: { code: "not_found", message: "The requested record was not found." }, request_id: "order-request" }) });
    }
  });
  await page.goto("/orders");
  await page.getByLabel("Order code").fill("ORD-DEMO-1");
  await page.getByRole("button", { name: "Check status" }).click();
  await expect(page.getByRole("heading", { name: "Order ORD-DEMO-1" })).toBeVisible();
  await expect(page.getByText("preparing")).toBeVisible();
  await page.getByLabel("Order code").fill("ORD-FOREIGN");
  await page.getByRole("button", { name: "Check status" }).click();
  await expect(page.locator(".operation-error[role='alert']")).toContainText("No matching order is available");
  await expect(page.getByRole("heading", { name: "Order ORD-DEMO-1" })).toHaveCount(0);
  await expect(page.locator(".operation-error")).not.toContainText("ORD-FOREIGN");
});

test("reservation stays proposed until explicit rejection reaches the backend", async ({ page }) => {
  let confirmationCalls = 0;
  let rejectionCalls = 0;
  let availabilityCalls = 0;
  await page.route("**/api/reservations/availability", async (route) => {
    availabilityCalls += 1;
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ status: "ok", data: { available: true } }) });
  });
  await page.route("**/api/reservations/proposals", (route) => route.fulfill({ json: { status: "ok", data: { id: proposalId, action_type: "create_reservation", status: "proposed", expires_at: proposedAction.expires_at } } }));
  await page.route(`**/api/reservations/actions/${proposalId}`, (route) => route.fulfill({ json: { action: proposedAction, request_id: "action-request" } }));
  await page.route(`**/api/reservations/actions/${proposalId}/confirm`, (route) => { confirmationCalls += 1; return route.fulfill({ status: 200, json: { status: "confirmed", reservation_id: "reservation-1", reservation_code: "RSV-DEMO", request_id: "confirm-request" } }); });
  await page.route(`**/api/reservations/actions/${proposalId}/reject`, (route) => { rejectionCalls += 1; return route.fulfill({ status: 204, body: "" }); });

  await page.goto("/reservations");
  await page.getByRole("button", { name: "Request cancellation" }).click();
  await expect(page.getByRole("button", { name: "Request cancellation" })).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: "New reservation" }).click();
  await expect(page.getByRole("button", { name: "New reservation" })).toHaveAttribute("aria-pressed", "true");
  await page.getByLabel("Date and time").fill("2027-01-01T19:00");
  await expect(page.getByLabel("Date and time")).toHaveValue("2027-01-01T19:00");
  await page.getByRole("button", { name: "Check availability" }).click();
  await expect.poll(() => availabilityCalls).toBe(1);
  await page.getByRole("button", { name: "Create proposal for review" }).click();
  await expect(page.getByRole("heading", { name: "Review this reservation proposal" })).toBeVisible();
  await expect(page.getByText("A proposal is not a confirmed reservation.")).toBeVisible();
  await expect(page.getByText(/RSV-DEMO/)).toHaveCount(0);
  expect(confirmationCalls).toBe(0);
  await page.getByRole("button", { name: "Reject proposal" }).click();
  await expect(page.locator(".operation-outcome")).toContainText("backend rejected the proposal");
  expect(rejectionCalls).toBe(1);
});

test("reservation confirmation reports success only after the confirm response", async ({ page }) => {
  let confirmationCalls = 0;
  await page.route("**/api/reservations/availability", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ status: "ok", data: { available: true } }) });
  });
  await page.route("**/api/reservations/proposals", (route) => route.fulfill({ json: { status: "ok", data: { id: proposalId, action_type: "create_reservation", status: "proposed", expires_at: proposedAction.expires_at } } }));
  await page.route(`**/api/reservations/actions/${proposalId}`, (route) => route.fulfill({ json: { action: proposedAction, request_id: "action-request" } }));
  await page.route(`**/api/reservations/actions/${proposalId}/confirm`, (route) => { confirmationCalls += 1; return route.fulfill({ status: 200, json: { status: "confirmed", reservation_id: "reservation-1", reservation_code: "RSV-DEMO-1", request_id: "confirm-request" } }); });

  await page.goto("/reservations");
  await page.getByRole("button", { name: "Request cancellation" }).click();
  await expect(page.getByRole("button", { name: "Request cancellation" })).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: "New reservation" }).click();
  await expect(page.getByRole("button", { name: "New reservation" })).toHaveAttribute("aria-pressed", "true");
  await page.getByLabel("Date and time").fill("2027-01-01T19:00");
  await expect(page.getByLabel("Date and time")).toHaveValue("2027-01-01T19:00");
  await page.getByRole("button", { name: "Check availability" }).click();
  await page.getByRole("button", { name: "Create proposal for review" }).click();
  await page.getByRole("button", { name: "Confirm this exact proposal" }).click();
  await expect(page.locator(".operation-outcome")).toContainText("Backend confirmed the reservation (RSV-DEMO-1)");
  expect(confirmationCalls).toBe(1);
  await expect(page.getByRole("button", { name: "Confirm this exact proposal" })).toHaveCount(0);
});

test("expired confirmation refreshes status and never reports a reservation success", async ({ page }) => {
  let statusCalls = 0;
  await page.route("**/api/reservations/availability", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ status: "ok", data: { available: true } }) });
  });
  await page.route("**/api/reservations/proposals", (route) => route.fulfill({ json: { status: "ok", data: { id: proposalId, action_type: "create_reservation", status: "proposed", expires_at: proposedAction.expires_at } } }));
  await page.route(`**/api/reservations/actions/${proposalId}`, (route) => {
    statusCalls += 1;
    const action = statusCalls === 1 ? proposedAction : { ...proposedAction, status: "expired" };
    return route.fulfill({ json: { action, request_id: "action-request" } });
  });
  await page.route(`**/api/reservations/actions/${proposalId}/confirm`, (route) => route.fulfill({ status: 410, contentType: "application/json", body: JSON.stringify({ error: { code: "proposal_expired", message: "The proposal can no longer be confirmed." }, request_id: "confirm-request" }) }));

  await page.goto("/reservations");
  await page.getByRole("button", { name: "Request cancellation" }).click();
  await expect(page.getByRole("button", { name: "Request cancellation" })).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: "New reservation" }).click();
  await expect(page.getByRole("button", { name: "New reservation" })).toHaveAttribute("aria-pressed", "true");
  await page.getByLabel("Date and time").fill("2027-01-01T19:00");
  await expect(page.getByLabel("Date and time")).toHaveValue("2027-01-01T19:00");
  await page.getByRole("button", { name: "Check availability" }).click();
  await page.getByRole("button", { name: "Create proposal for review" }).click();
  await page.getByRole("button", { name: "Confirm this exact proposal" }).click();
  await expect(page.locator(".operation-error[role='alert']")).toContainText("expired");
  await expect(page.locator(".operation-outcome")).toContainText("proposal expired");
  await expect(page.locator(".operation-outcome")).not.toContainText("confirmed the reservation");
});

test("reservation cancellation is proposed and confirmed as a separate backend action", async ({ page }) => {
  const cancellationAction = {
    id: proposalId,
    action: "cancel_reservation",
    status: "proposed",
    expires_at: proposedAction.expires_at,
    reservation: null,
    reservation_code: "RSV-DEMO-2",
  };
  await page.route("**/api/reservations/lookup", (route) => route.fulfill({ json: {
    status: "ok",
    data: { reservation_code: "RSV-DEMO-2", party_size: 3, starts_at: "2027-01-02T19:00:00+05:30", status: "confirmed" },
  } }));
  await page.route("**/api/reservations/cancellation-proposals", (route) => route.fulfill({ json: {
    status: "ok",
    data: { id: proposalId, action_type: "cancel_reservation", status: "proposed", expires_at: proposedAction.expires_at },
  } }));
  await page.route(`**/api/reservations/actions/${proposalId}`, (route) => route.fulfill({ json: { action: cancellationAction, request_id: "action-request" } }));
  await page.route(`**/api/reservations/actions/${proposalId}/confirm`, (route) => route.fulfill({ status: 200, json: {
    status: "cancelled", reservation_id: "reservation-2", reservation_code: "RSV-DEMO-2", request_id: "confirm-request",
  } }));

  await page.goto("/reservations");
  await page.getByRole("button", { name: "Request cancellation" }).click();
  await expect(page.getByRole("button", { name: "Request cancellation" })).toHaveAttribute("aria-pressed", "true");
  await page.getByLabel("Reservation code").fill("RSV-DEMO-2");
  await page.getByRole("button", { name: "Find reservation" }).click();
  await expect(page.getByRole("heading", { name: "Reservation RSV-DEMO-2" })).toBeVisible();
  await page.getByRole("button", { name: "Request cancellation proposal" }).click();
  await expect(page.getByRole("heading", { name: "Review this cancellation proposal" })).toBeVisible();
  await expect(page.getByText("RSV-DEMO-2").last()).toBeVisible();
  await page.getByRole("button", { name: "Confirm this exact proposal" }).click();
  await expect(page.locator(".operation-outcome")).toContainText("Backend confirmed the cancellation (RSV-DEMO-2)");
});

test("handoff displays only the persisted reference and status returned by FastAPI", async ({ page }) => {
  await page.route("**/api/assistant/history", (route) => route.fulfill({ json: { request_id: "history-request", messages: [] } }));
  let handoffBody: unknown;
  await page.route("**/api/handoffs", async (route) => {
    handoffBody = route.request().postDataJSON();
    await route.fulfill({ status: 201, json: { ticket_reference: "00000000-0000-4000-8000-000000000777", status: "open", request_id: "handoff-request" } });
  });
  await page.goto("/assistant");
  await page.getByLabel("Short summary").fill("Please explain the demo menu data.");
  await page.getByRole("button", { name: "Submit handoff" }).click();
  await expect.poll(() => handoffBody).toEqual({ reason: "customer_request", summary: "Please explain the demo menu data." });
  await expect(page.getByText("00000000-0000-4000-8000-000000000777")).toBeVisible();
  await expect(page.locator(".handoff-result")).toContainText("open");
});
