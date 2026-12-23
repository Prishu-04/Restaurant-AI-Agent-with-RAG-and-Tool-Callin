# Phase 6 — Versioned API and Streamlit demo

## Delivered

- Added shared FastAPI dependencies for settings, demo-token authentication and persisted session ownership, database session lifecycle, agent orchestration, and request IDs.
- Added `/api/v1/chat`, `/api/v1/sessions/history`, `/api/v1/actions/{id}`, distinct confirm/reject endpoints, and session-owned handoff create/status endpoints.
- Added strict boundary request/response schemas. Chat responses expose only assistant text, language, citation metadata, request ID, a safe action card, and/or handoff ticket state. Internal tool arguments and provider reasoning are not returned.
- Added application use cases and persistence support for session-owned chat history, safe pending-action presentation, and handoff status.
- Added structured safe errors for validation, authentication, missing/foreign-owned records, proposal conflicts/expiry, provider timeouts, and database failures.
- Added configurable CORS, a request body byte limit, per-client in-process rate limit, and the configured demo bearer token bound to a configured synthetic session. No token is hardcoded.
- Replaced the disabled Streamlit landing page with a client of `/api/v1`; it shows chat history, citations, order/reservation interaction, exact pending-action details, deliberate Confirm/Reject controls, and handoff status.
- Documented a staff-only PostgreSQL CLI view for handoff tickets; no staff UI is included.

## Architecture conformance

HTTP schemas live in `app/adapters/inbound/http/v1/schemas.py`. Route functions map these boundary values to the Phase 5 agent or application use cases. No route imports repository implementations or ORM models. The new AST architecture test enforces this rule. Streamlit imports only `ui.api_client` and standard/third-party UI modules; its architecture test prohibits backend and database imports. Confirm and Reject call separate authenticated HTTP endpoints. Session IDs are untrusted selectors: each request validates the bearer token and resolves the session to an owned customer before invoking protected operations.

Chat persistence stores user/assistant text, returned citation metadata, and a pending-action ID only. Action responses are mapped to safe display DTOs. A reservation confirmation card includes exact action, local date/time, configured timezone, party size, and expiry. Confirmation invokes the Phase 4 approval use case directly, without another LLM call.

## Verified HTTP smoke journeys

The deterministic HTTP end-to-end smoke test verified:

1. A policy question returns citation metadata.
2. An owned sample order question returns the preparing status.
3. A reservation proposal returns exact local date/time/timezone/party size.
4. A different session cannot read or confirm that proposal.
5. Rejecting a proposal prevents a reservation mutation.
6. Confirming a separate proposal returns a reservation reference and creates exactly one fake reservation result.
7. Handoff submission returns a ticket reference; only its originating session can read status.
8. Session history, liveness, and OpenAPI docs return successfully.
9. Invalid auth, invalid input, oversized request, and rate limiting return structured safe errors.
10. A valid demo token cannot switch to a different session when the server has a configured demo session ID.

These are API-level smoke journeys using deterministic service doubles. The real PostgreSQL/pgvector integration tests remain the evidence source for transaction and persistence behavior and were not substituted by the doubles.

## Checks

Final verification: **71 passed, 8 skipped** in the full local suite. Skips are PostgreSQL/pgvector integration tests. Ruff, format check, `uv lock --check`, and all three `lint-imports` contracts passed. Docker-backed database verification remains unrun in this environment.
