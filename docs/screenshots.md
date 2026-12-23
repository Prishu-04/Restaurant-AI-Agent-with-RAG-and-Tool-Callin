# Screenshot evidence status

No UI screenshots are checked into this repository. This review ran real API/UI containers and verified UI/API health, but this environment did not provide an interactive browser capture tool. No generated or edited image is presented as evidence.

Capture these states manually from the running synthetic local demo before adding images:

1. A Hindi policy answer with its visible source expander open.
2. Exact structured menu details for `BOWL-001`.
3. Owner-scoped `ORD-1001` status.
4. A pending reservation card showing date, local time/timezone, party size, expiry, Confirm and Reject controls.
5. The rejected proposal result and the separately confirmed proposal result.
6. A created human handoff ticket reference/status.

Before capture, verify the selected synthetic session, remove unrelated conversation history, hide credentials and browser secrets, and confirm that no real customer data is visible. Do not crop or edit a screenshot in a way that changes the displayed result. Add the original image files under `docs/screenshots/` only after reviewing them for sensitive content.

The local smoke evidence in `phase-9-report.md` covers the health, owner-scoped order, proposal rejection/confirmation, and handoff API journeys. It skipped model-backed chat/citation, so it does not establish the first screenshot state.
