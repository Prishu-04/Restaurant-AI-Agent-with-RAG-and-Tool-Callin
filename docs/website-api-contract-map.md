# Website API contract map

Source of truth: generated FastAPI OpenAPI from `app.main:app` using the repository virtualenv, plus `app/adapters/inbound/http/v1/{conversation,schemas,tools,health}.py`, `dependencies.py`, application use cases, tests and migrations. The API title/version is `Restaurant AI Agent API` / `0.1.0`. Authenticated routes require `Authorization: Bearer <DEMO_API_TOKEN>` and `X-Demo-Session-ID`; backend resolves the customer from the persisted session. Errors are normalized by `app/adapters/inbound/http/errors.py`; rate/body middleware returns structured `error.code/message` and `request_id`.

## Existing contract inventory

| Method and path | Request | Response | Auth and scope | Errors / idempotency | Evidence/tests |
|---|---|---|---|---|---|
| `GET /health/live` | none | `{status: "live"}` | Public | 200; no business effect | `tests/api/test_health.py` |
| `GET /health/ready` | none | `{status: "ready"}` or 503 `{status: "not_ready"}` | Public | DB readiness failure is 503 | `tests/api/test_health.py` |
| `GET /api/v1/menu` | optional `query`, `category`, `dietary_tag`, `limit=1..200` | `{categories[],items[],total,request_id}`; items contain exact SKU/name/description/price_minor/currency/category/is_available/allergens/dietary_tags | Public read-only synthetic catalogue; no customer/session scope | 422 invalid filters; `Cache-Control: public, max-age=30`; no writes | `tests/api/test_public_menu.py`, `tests/unit/application/test_browse_public_menu.py`; ADR `docs/adr/public-menu-read-api.md` |
| `POST /api/v1/chat` | `{message: string}` 1–4000 chars | `{message, language: en\|hi, citations[], request_id, pending_action?, handoff_state?}` | Demo bearer + session; owner/session supplied server-side | 401 auth; 413 oversized; 422 schema; 503 provider unavailable; request middleware 413/429. Request/response, no streaming. No request idempotency key. | `tests/e2e/test_core_journeys.py`; agent/citation unit tests |
| `GET /api/v1/sessions/history?limit=1..200` | query limit, default 100 | `{messages:[{id,role,message,created_at,citations[],pending_action_id?}],request_id}` | Demo bearer + configured session | 401; schema/query validation. Read-only. | `tests/e2e/test_core_journeys.py` |
| `POST /api/v1/tools/{tool_name}` | `{arguments: object}`; per-tool strict Pydantic schemas | `{status, data}` typed by selected tool | Demo bearer + session; order/reservation lookup uses resolved customer; pending action bound to customer/session | 401, 422 transport, invalid tool/args mapped via domain handler; proposal tools require `idempotency_key`; read tools no mutation. | typed registry and e2e tests; per-tool application tests |
| `GET /api/v1/actions/{action_id}` | UUID path | `{action:{id,action,status,expires_at,reservation?,reservation_code?},request_id}` | Demo bearer; customer AND session ownership | 401; owned/missing/foreign normalized not-found; read-only | write safety and e2e tests |
| `POST /api/v1/actions/{action_id}/confirm` | UUID path; request ID is generated/correlated by middleware, not a business idempotency field | `{status: confirmed\|cancelled,reservation_id,reservation_code?,request_id}` | Demo bearer; action owner/session; application rechecks status, expiry, action details, current business constraints | 401; 409 conflict; 410 expired. Replay behavior is application idempotent under DB transaction/locking. | `tests/unit/application/test_reservation_write_safety.py`, `tests/integration/test_phase4_write_safety.py`, e2e |
| `POST /api/v1/actions/{action_id}/reject` | UUID path, no body | 204 | Demo bearer; owner/session | 401; 409 state conflict. Rejection is an audited state transition; repeated/invalid state not promised idempotent by HTTP contract. | write-safety and e2e tests |
| `POST /api/v1/handoffs` | `{reason: customer_request\|allergy_question\|service_issue\|other, summary: string}` 3–500 chars | 201 `{ticket_reference,status,request_id}` | Demo bearer; ticket bound to current session | 401, 422; no idempotency key specified. Creates ticket and audit event. | `tests/e2e/test_core_journeys.py`, repository integration tests |
| `GET /api/v1/handoffs/{ticket_id}` | UUID path | `{ticket_reference,status,request_id}` | Demo bearer; originating session only | 401; foreign/missing normalized not-found. Read-only. | handoff use case + e2e |

Tool dispatch contract (all at `POST /api/v1/tools/{tool_name}`):

| `tool_name` | Strict arguments | Result data | Auth/safety |
|---|---|---|---|
| `search_menu` | optional query/category/dietary_tag, limit 1–50 | `items[]`: sku, name, description, price_minor, currency, category, is_available, allergens, dietary_tags | Demo auth currently required although facts are not user-owned; no dedicated public route. |
| `get_menu_item_details` | sku | Same menu item fields | Demo auth; no public API contract. |
| `get_order_status` | order_code | order_code, status, estimated_ready_at, fulfillment_type | Owner-scoped using server customer context. |
| `get_reservation` | reservation_code | reservation_code, party_size, starts_at, status | Owner-scoped using server customer context. |
| `check_reservation_availability` | timezone-aware starts_at, party_size 1–20 | available boolean | Authenticated demo context; read-only. |
| `propose_reservation` | timezone-aware starts_at, party_size, required idempotency_key | proposal id/type/status/expiry | Proposal only; server derives owner/session. |
| `propose_reservation_cancellation` | reservation_code, required idempotency_key | proposal id/type/status/expiry | Proposal only; owner check. |
| `request_human_handoff` | reason enum and summary | id/status | Session-bound create; audited. |

HTTP security configuration: `app/main.py` allows configured origins, methods GET/POST/OPTIONS, headers Authorization/Content-Type/X-Demo-Session-ID/X-Request-ID, exposes X-Request-ID, and disables credentialed CORS. Default CORS origin is Streamlit localhost. API is bearer-based and does not issue browser cookies. Middleware caps request bodies and per-client in-process rate; request ID is returned in header and selected response DTOs. No SSE/streaming API exists.

## Page-to-contract route matrix

“Coverage” names existing tests or states missing. Error mapping must preserve safe status/code and never expose provider/internal payloads.

| Website route/capability | Existing endpoint(s) | Request / response | Auth requirement | Errors / idempotency | Coverage and status |
|---|---|---|---|---|---|
| `/` landing and demo notice | none | Static presentation copy only; no operational claims | none | N/A | Can be built from labeled copy. |
| `/menu` category/filter/detail | `GET /api/v1/menu` | Typed `PublicMenuResponse` with exact menu item fields and complete categories | Public, read-only; no customer identity or shared demo credential required | 422 invalid filters; short public cache; no writes | Implemented in `public_menu.py` and `BrowsePublicMenu`; unit/API coverage; ADR `public-menu-read-api.md`. |
| `/assistant` chat | `POST /api/v1/chat`; `GET /api/v1/sessions/history?limit=1..200` | `ChatRequest`/`ChatResponse`; `HistoryResponse`; typed citations, pending action and handoff fields | Shared server-configured demo bearer/session; no session-creation endpoint | 401/413/422/503/429; synchronous request/response; no streaming or language preference field. Backend infers `en`/`hi` from input script. | Backend deterministic HTTP journey and agent/citation unit tests. Website uses a bounded same-origin proxy and typed client. Stable per-visitor identity remains **MISSING**; conversation history is shared in the configured synthetic session. |
| `/orders` authorized lookup | Tool `get_order_status` via allow-listed same-origin route | `{arguments:{order_code}}` -> typed status and fulfillment | Server-held shared demo session resolves synthetic owner; API predicates the order code by authenticated customer | Foreign/missing is generic 404; read-only | Existing owner-scoped unit/integration/e2e and website controlled API tests. Browser customer identity remains **MISSING**; page discloses shared demo scope. |
| `/reservations` availability and proposal | Tools `check_reservation_availability`, `propose_reservation`, `get_reservation`, `propose_reservation_cancellation` | Strict tool argument/result DTOs; proposal uses required idempotency key | Shared demo session; all reservation lookups/actions are customer/session scoped | validation, conflict, expired; same-key proposal retry returns the existing pending action | Existing unit/integration/write-safety tests plus website controlled API journey tests. |
| `/reservations` review/confirm/reject | `GET /api/v1/actions/{id}`, POST confirm/reject | ActionResponse; ConfirmResponse; reject 204 | Shared bearer/session and action owner/session | 409 conflict, 410 expired; confirm replay application-idempotent | PostgreSQL write-safety tests and e2e. Preserve explicit click and server result. |
| `/reservations` customer cancellation | `propose_reservation_cancellation` tool, then action routes | code + idempotency key -> proposal/action card | Same owner/session | validation/not found/conflict/expiry | Covered by use-case/write safety; expose only exact returned proposal. |
| `/assistant` handoff | `POST /api/v1/handoffs` | `{reason,summary}` -> server-returned `ticket_reference,status,request_id` | Shared bearer/session; ticket bound to originating session | 401/422; create has no idempotency key; UI does not retry an uncertain submission | Existing use-case/e2e/repository tests plus website controlled API test. |
| `/about`, `/privacy` | none | Static copy must describe actual synthetic demo and limits | none | N/A | No assertion of legal or production controls beyond implementation evidence. |
| `/staff/sign-in` | none | No staff auth request/response DTO | none available | N/A | **MISSING** all staff auth. |
| `/staff` overview | none | No authorized summary DTO | none available | N/A | **MISSING** staff role and overview API. |
| `/staff/handoffs` list/filter/detail/assign/resolve | only session-owned `GET /api/v1/handoffs/{id}` | No queue DTO; no staff action DTO | No staff principal/role | No staff idempotency/audit actor contract | **MISSING** queue and operations. Customer route cannot be broadened. |
| `/staff/reservations` | only customer-owned get/proposal tools | No staff search/detail/action DTO | No staff principal/role | No staff policy | **MISSING** staff scope/actions. |
| `/staff/activity` | none; audit table exists | No audit-read DTO/filter | No staff principal/role | N/A | **MISSING**; persistence does not authorize reads. |
| `/staff/settings` | none | No profile/session DTO | No staff principal/role | N/A | **MISSING**. Omit until capability exists. |

## Required API additions and ordering

1. Add public read-only menu/categories contract through application use case and FastAPI adapter, independent from generic LLM tool dispatch; define cache and unknown allergen semantics.
2. Before customer protected lookup exposure, replace shared browser-demo credential pattern with a deliberate server-held demo access/session bootstrap or user identity contract. At minimum BFF keeps current shared secret out of bundles, but users still share one customer scope; call out this limitation in UI.
3. Before staff UI implementation, build backend staff identity, permission, object-scope and audit actor contracts. Add endpoints and direct API authorization tests.
4. If fresh sessions, secure cookies or CSRF are selected, version their request/response and error schemas and update CORS/deployment docs. Keep FastAPI authoritative.

Do not use Next.js handlers to synthesize any missing menu, identity, queue, reservation or activity data.
