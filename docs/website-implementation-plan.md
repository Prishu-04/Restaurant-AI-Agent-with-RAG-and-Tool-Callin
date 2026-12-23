# Website implementation plan

## Product and architecture constraints

Build Option 3: one customer website plus a separate protected staff workspace, using the Warm Premium direction in `WEBSITE-DESIGN-IMPLEMENTATION-SPEC.md`. Add one Next.js App Router presentation application under `frontend/`; retain `ui/` Streamlit for local/internal demo and regression. FastAPI stays the only business authority; domain/application/ports/adapters and PostgreSQL/pgvector remain intact. The browser calls a same-origin thin Next.js BFF; see `docs/adr/website-bff-boundary.md`. BFF proxies bytes/status and safe headers only. It does not implement auth policy, reservation rules, tool/RAG orchestration, data access or business writes.

## Page-by-page plan and API dependencies

| Page | Delivery plan | API dependency / gate |
|---|---|---|
| `/` | Editorial hero, demo notice, CTA, capability links. Use only static, explicitly labeled product copy; no invented venue facts or ratings. | None. |
| `/menu` | Category/filter/detail view with real price/allergen/dietary/availability fields, loading/empty/error states. | First add dedicated public versioned menu/category read API. Current generic authenticated tools are not a public page contract. |
| `/assistant` | Typed chat/history UI, backend citations, safe text/approved Markdown, typed action/handoff cards, retry and timeout states. No streaming UI unless backend later adds a streaming contract. | Existing chat/history; demo identity/session strategy and BFF before browser use. |
| `/orders` | Authorized synthetic order lookup with generic not-found behavior and clear demo limitation. | Existing owner-scoped tool only. Do not expose with a shared browser credential as if it were individual identity; add customer auth/session capability or explicitly limit the demo surface. |
| `/reservations` | Availability, proposal review, explicit confirm/reject, expiry and server-returned final state. | Existing tool proposals and action endpoints. Preserve action id, expiry, request correlation and idempotency; do not claim success before API response. |
| `/about` | Explain project, synthetic data and mock operation scope. | Static copy verified against implementation. |
| `/privacy` | Explain actual data captured/retained and demo limitations. | Verify against chat history, logs and persistence; do not state controls not implemented. |
| `/staff/sign-in` | Protected sign-in and session-expiry behavior. | Blocked until FastAPI staff auth/session/revocation endpoints and roles are implemented. |
| `/staff` | Authorized operational summary. | Blocked until staff overview use case/API exists. |
| `/staff/handoffs` | Queue, filters, safe details and only supported actions. | Blocked until staff queue/scope plus assign/resolve use cases and audit exist. |
| `/staff/reservations` | Scoped search/detail and approved operator actions. | Blocked until staff policy, ownership/object scope and endpoints are implemented. |
| `/staff/activity` | Read-only filtered audit activity with minimum data. | Blocked until authorized audit query and response DTO exist. |
| `/staff/settings` | Add only if profile/session management is genuinely supported. | No current contract; omit or clearly show no supported capability, not fake controls. |

## Proposed frontend structure

```text
frontend/
  app/
    (customer)/                 # /, menu, assistant, orders, reservations, about, privacy
    (staff)/staff/              # staff sign-in and protected route layouts/pages
    api/backend/[...path]/      # thin same-origin proxy only, if route-handler proxy chosen
    error.tsx not-found.tsx loading.tsx layout.tsx
  components/
    ui/                         # maintained accessible primitives
    customer/ staff/ shared/
  lib/
    api/                        # one typed versioned client and DTO/error schemas
    brand/                      # replaceable demo identity/copy configuration
    security/                   # transport-only cookie/session helpers; no policy
  styles/                       # Warm Premium tokens and global typography
  public/                       # verified licensed local assets only
  tests/                        # unit/component/e2e
  package.json pnpm-lock.yaml tsconfig.json
```

Keep server secrets out of `NEXT_PUBLIC_*`, browser bundles, localStorage and source maps. Browser requests should use same-origin cookies to the BFF only after the session mechanism is approved; the BFF must use CSRF protections for cookie-authenticated mutations. Until backend auth contract exists, do not ship a production-grade staff login or user-private routes.

## Phase dependency sequence

1. **Phase 0 — complete:** audit, route map, attribution review, implementation plan and BFF boundary ADR.
2. **Backend API prerequisite (before pages needing it):** dedicated public menu contract; define safe customer/session bootstrap; then staff auth and permission model/API. Keep each change in Clean/Hex layers with migrations, architecture tests and ADRs where structural.
3. **Phase 1:** create frontend, pin compatible Next/React/Tailwind, pnpm lock, shared Warm Premium tokens/primitives, route layouts/placeholders, error boundaries, smoke test setup, license notices. No feature journey implementation.
4. **Phase 2:** customer shell, landing/about/privacy, menu layout and API integration only if menu endpoint lands; responsive navigation and browser smoke tests.
5. **Phase 3:** assistant, history, citations, safe response rendering and pending proposal presentation using real API; no second agent.
6. **Phase 4:** menu/order/reservation/handoff journeys against real API, write-safety and ownership E2E tests.
7. **Phase 5:** staff sign-in/dashboard/queue/reservations/activity only after backend security APIs and direct API role/object-scope tests pass.
8. **Phase 6:** accessibility, responsive, localization claims, SEO and private-route noindex/cache controls.
9. **Phase 7:** full-stack, architecture, security, secret scan and browser test gates; fix and rerun in-scope defects.
10. **Phase 8:** provider comparison using current primary docs and approved budget/regions, manifests/CI/staging, explicit paid-resource approval, rollback and live staging checks. No production deployment.
11. **Phase 9:** production only after staging success, user approval, secret readiness, migration/rollback plan and verified live E2E. No deployment claim absent evidence.
12. **Phase 10:** final docs/portfolio handover based on measured behavior.

Only execute the phase the user supplies. Stop at every phase boundary.

## CI and release gates

Retain current backend CI. Add frontend pnpm frozen-lockfile install, lint, typecheck, unit/component tests, production build, Playwright browser smoke and license/dependency checks. Add cross-boundary checks that prohibit frontend DB/LLM SDK access and ensure BFF route handlers only proxy. Backend CI must continue full tests with PostgreSQL/pgvector, import-linter, architecture tests, Ruff, scoped type checks, migrations/evaluation and container builds. Phase 7 adds direct API auth tests, CSRF/CORS checks, confirmation replay/expiry/revalidation, XSS-safe rendering and bundle secret scanning.

## Deployment and rollout prerequisites

Existing local Compose is db/API/Streamlit, with loopback-published API/UI and private DB. Existing deployment doc is an optional hosted split, not verified deployment. Website rollout likely adds a Node-capable frontend host/container and updates exact API CORS only if browser traffic reaches API directly; selected BFF topology means browser-to-BFF same origin and BFF-to-API server networking. Keep DB private, HTTPS at edges, secrets in server/provider secret store, health checks and bounded request/provider timeouts. Preserve Streamlit deploy/use where useful.

Provider is intentionally undecided: current provider documentation, selected regions, private networking, container runtime, managed PostgreSQL/pgvector support, connection limits, backups, quotas, monthly budget and account approval have not been validated for a chosen topology. Phase 8 must cite current official docs, present expected cost/region tradeoffs, obtain explicit approval before paid resource creation, prepare rollback and only then stage. No resource creation, domain purchase or production release is authorized by this plan.

## Main risks and acceptance evidence

- Shared demo bearer/session is not individual identity; BFF hides its secret but does not cure shared data scope.
- Public menu and all staff APIs are missing.
- Generic tool dispatch is an agent contract, not a stable website catalogue API.
- No arbitrary session creation, browser cookie/CSRF scheme or streaming response exists.
- Handoff queue and staff audit access do not exist; DB audit table is not a read API.
- Template assets may have separate licenses from repository code; verify individually.
- Hosted provider and costs are unresolved; no deployment assertion is allowed.

Acceptance evidence is actual OpenAPI and DTO contracts, backend tests including direct unauthorized calls, API-backed browser tests, responsive/accessibility checks, immutable template revisions/notices, CI output, staging verification and final live endpoint checks as relevant to each supplied phase.
