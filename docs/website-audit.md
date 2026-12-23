# Website Phase 0 audit

## Scope and repository baseline

Inspected the repository on branch `main` at the repository root. `git status --short` was empty before the audit documents were created; no user changes were present to preserve. There is no root or `frontend/` JavaScript package manifest. Existing presentation is `ui/`, a Streamlit HTTP client. Keep it as the internal/local demo and regression reference while adding one Next.js presentation app under `frontend/`; do not replace it.

The four source requirements were read: `README.md`, `PHASE-BY-PHASE-PROMPTS.md`, `WEBSITE-DESIGN-IMPLEMENTATION-SPEC.md`, and `WEBSITE-UI-AND-DEPLOY-PHASE-PROMPTS.md`. User direction is locked to Option 3, customer website plus protected staff workspace, Warm Premium.

### Observed architecture and capability

- Python 3.12 FastAPI modular monolith. `app/domain/` holds entities/policies; `app/application/` holds ports, use cases, orchestration, tool schemas and citation services; inbound HTTP/CLI adapters are under `app/adapters/inbound/`; SQLAlchemy/pgvector, provider, embedding and document adapters are outbound. `app/bootstrap.py` is the composition root.
- Import-linter contracts and `tests/architecture/test_import_boundaries.py` enforce inward dependencies and keep Streamlit away from backend/database imports.
- Alembic revisions `0001_initial_schema` and `0002_knowledge_document_versions` define synthetic customers, menu, orders, reservations, knowledge documents/chunks, chat sessions/messages, pending actions, handoff tickets and audit events. PostgreSQL is structured truth; pgvector is retrieval support.
- RAG uses a configured 384-dimensional multilingual embedding model, versioned active documents, exact retrieval, minimum score filtering and citation metadata validation. Chat is synchronous; no streaming contract exists.
- Typed tool allow-list includes menu search/detail, owner-scoped order/reservation reads, availability, reservation proposal/cancellation proposal and handoff. Confirmation is a separate API endpoint and is not an LLM tool.
- Customer auth is a shared configured bearer token plus `X-Demo-Session-ID`; the backend validates the token, configured session and session-to-customer mapping. This is demo access, not individual customer identity.
- Handoff creation/status is scoped to the originating session. `handoff_tickets` and audit records exist, but no staff identity, role, staff login, queue, assignment, resolution use case/API or staff audit-read API exists.
- Existing app API is FastAPI; existing useful UI is Streamlit. `Dockerfile.api`, `Dockerfile.ui` and Compose run API, UI and private pgvector DB. `.github/workflows/ci.yml` gates Python tests, import architecture, Ruff, scoped mypy, evaluation, container builds and Compose parsing. No website/frontend CI exists yet.

### Verification baseline

Executed without installing dependencies, using `.venv` tools:

| Command | Result |
|---|---|
| `& .\\.venv\\Scripts\\pytest.exe -q` | 77 passed, 10 skipped, 1 Starlette deprecation warning, 5.35s. Integration skips reflect absent configured PostgreSQL integration environment in this run. |
| `& .\\.venv\\Scripts\\pytest.exe -q tests/architecture` | 2 passed, 0.12s. |
| `& .\\.venv\\Scripts\\lint-imports.exe` | 3 contracts kept, 0 broken; 97 files / 292 dependencies. |
| Ruff check and format check | Passed; 126 files already formatted. |
| Scoped mypy command from CI | Passed; 6 source files, no issues. |
| `docker compose config --quiet` | Passed. |
| OpenAPI generation via local `.venv` | Succeeded; route/schema details are mapped in `website-api-contract-map.md`. |
| Frontend checks | Not applicable: no `package.json`, frontend app, lockfile, or frontend tests. Node v24.21.0 and npm 11.19.0 are present. |

An initial attempt using `uv` failed because `uv` is not on PATH; the local virtualenv executables were then used successfully. These results are the current workspace baseline, not a rerun of historical CI or the PostgreSQL-backed 87-test Phase 9 run described in `docs/phase-9-report.md`.

## Staff security gap assessment

Current authentication cannot be extended into a staff dashboard by hiding routes or sharing the demo token. There are no staff principals, credential lifecycle, roles/permissions, session revocation, tenant/object scope rules for staff, or staff API routes. Handoffs are only visible to their creating demo session. Reservation reads/actions are customer-owned and confirmation-gated; they do not define operator capabilities. Audit events are written for operations but have no authorized read API and cannot serve as an implicit staff authorization mechanism.

Before staff pages can be functional, a backend phase must define and implement, through domain/application ports/use cases/outbound persistence/inbound FastAPI and the composition root:

1. Synthetic staff principal and credential/session lifecycle, secure authentication, expiry/revocation, and non-shared account records.
2. Explicit least-privilege roles and action matrix; object-scope policy for queue, reservation and activity data.
3. Protected APIs for sign-in/session/logout, authorized overview, handoff queue/detail and only supported assign/resolve operations, reservation search/detail and approved actions, and filtered read-only audit/activity if required.
4. Transactional state transitions and audit events for each operator action; tests for anonymous/customer/viewer/operator/cross-record/expired/revoked requests.
5. Secure cookie/CSRF design if cookies are used, or server-held tokens in the BFF. No hard-coded shared production credential.

Until then `/staff/*` may only be a non-operational placeholder; Phase 5 cannot honestly pass acceptance.

## Reuse and deployment decisions

- Retain Streamlit as internal/local tooling. New `frontend/` is a presentation client only. No database or provider integration enters Next.js.
- Use one same-origin Next.js BFF for browser API traffic because current auth requires an API bearer and demo session header that cannot safely be embedded in the browser. The BFF may store/forward transport credentials and pass through status/body/safe headers/request ID; it cannot make authorization decisions or implement business logic. This does not solve real per-customer/staff identity: backend auth redesign remains a prerequisite for protected staff and meaningful customer privacy.
- No deployment provider is selected. The existing deployment document describes an optional Render/API + managed PostgreSQL + Streamlit topology, but does not establish current regional fit, private networking, pricing, pgvector availability for a chosen plan, or approval. User has not approved paid resource creation. Re-evaluate official provider documentation, regions, private networking, container support, pgvector, secrets, backup, budget and approval during Phase 8. No resources were created.
- Risks: public use of the shared demo secret; no public menu API; tool endpoint is not a stable public catalogue contract; no arbitrary session creation; no staff access model; no user-safe cookie/CSRF contract; in-process rate limiting does not coordinate across replicas; no streaming; no hosted deployment evidence.

## Phase 0 conclusion

The selected design can be integrated without replacing FastAPI or Clean/Hexagonal boundaries. Website work depends on backend API additions and security design before operational staff pages and a dedicated public menu page. This phase added documentation only; no application code, packages, schemas, services or external resources changed.
