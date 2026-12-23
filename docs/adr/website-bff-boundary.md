# ADR: Use a same-origin BFF for browser-to-FastAPI transport

- Status: Accepted for website transport boundary; customer/staff identity remains a separate backend prerequisite.
- Date: 2026-12-23.

## Context

The existing FastAPI API accepts a shared configured bearer token and `X-Demo-Session-ID`. `app/adapters/inbound/http/dependencies.py` validates the bearer with constant-time comparison, checks the configured session and resolves its customer from persisted session data. `app/main.py` configures allow-listed CORS with credentials disabled, but the token/session are currently injected by the Streamlit server-side client (`ui/api_client.py`). There are no browser cookies, CSRF contract, individual customer identity, staff identity/roles or staff routes. Chat is request/response, not streaming.

Sending `DEMO_API_TOKEN` from a browser would disclose a shared secret and expose the configured demo customer scope. Direct CORS does not make that credential safe. A BFF can keep transport credentials server-side, but cannot turn the shared session into distinct identities or authorize staff.

## Decision

Use a same-origin Next.js route-handler BFF as a thin HTTP proxy for browser requests to the existing versioned FastAPI API. Store any temporary demo transport credential server-side only. Proxy method/path allow-list, request body bytes, upstream status, content type and safe response headers including correlation ID. Bound timeouts and body size. Do not parse business DTOs to alter meaning; do not persist business state; do not call PostgreSQL, pgvector or LLM providers; do not perform authorization or reservation/handoff transitions.

Do not expose orders as individually authorized or ship an operational staff workspace until backend identity/session and role/object-scope contracts exist. The BFF is a transport boundary, not a substitute for those capabilities. When cookie sessions are added, require Secure, HttpOnly, appropriate SameSite policy, CSRF defenses on mutations and explicit origin validation; FastAPI remains responsible for business authorization on every protected request.

## Consequences

- Browser bundles never receive the shared bearer token; browser-to-BFF is same-origin and avoids current browser CORS dependency.
- BFF introduces a Node runtime and deployment component. It must be stateless and thin, with API base URL/credentials as server-only secrets.
- Current shared demo session remains shared at the backend until replaced. BFF alone does not provide user privacy or staff security.
- No streaming behavior is required by the current synchronous API. If FastAPI later adds streaming, proxy bytes/status/headers without buffering or changing events and add specific tests.
- Public menu may eventually be read directly only if it has an intentionally public API and deployment security review; default topology remains through typed transport.

## Alternatives considered

1. **Direct browser-to-FastAPI with bearer:** rejected because the current token is a shared secret and cannot be kept out of browser storage/bundles; current CORS allows origins but is not an identity mechanism.
2. **BFF owns user/staff authorization or business operations:** rejected because it violates backend source-of-truth and Clean/Hex boundaries.
3. **No BFF, wait for cookie auth and same-origin hosting:** possible later if the backend and deployment provide a verified same-origin cookie contract. Current API has none, so not selected for initial transport design.

## Verification and follow-up

Phase 0 evidence: OpenAPI exposes bearer-protected API contracts; `dependencies.py` requires bearer plus demo session header; CORS has credentials disabled; no cookie/session issuance or staff auth routes exist. Phases 3/4 implement allow-listed same-origin routes in `frontend/src/lib/server/fastapi-proxy.ts` for assistant chat/history, owner-scoped order/reservation tools, proposal actions and handoff. The proxy holds `DEMO_API_TOKEN` and `DEMO_SESSION_ID` server-side, bounds request/response bodies and time, and passes through status, body, content type and request ID. The public menu route requires only `BACKEND_API_BASE_URL` and forwards to the separate public catalogue contract. Tests use controlled upstream responses and verify outbound URLs, headers, bodies, safe response headers, missing configuration, timeout handling and body limits. The UI displays the configured shared-session warning. Per-visitor identity and private customer operation history remain unresolved; the shared synthetic session must not be treated as customer authentication. Backend auth/session redesign requires its own ADR and tests before staff Phase 5.
