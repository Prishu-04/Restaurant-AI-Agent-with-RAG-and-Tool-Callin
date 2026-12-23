# Restaurant AI Agent with RAG and Tool Calling

> Implementation-verified companion to `README.md`. The README is preserved unchanged as requested. It contains the original project brief and target architecture; use this file and `docs/phase-9-report.md` for completed behavior and verification evidence.

A demo-only restaurant assistant that answers policy questions from retrieved documents, reads exact operational facts through typed tools, and requires a separate user decision before reservation writes. It uses synthetic data and is not connected to a restaurant, POS, payment processor, or booking provider.

## Problem and implemented journeys

FAQ answers can become stale, while an unconstrained model can invent menu or order facts and perform unintended actions. This project separates document evidence, relational records, model output, and write authorization.

- English/Hindi policy questions use retrieval and return source metadata when evidence is sufficient.
- Exact menu questions use structured PostgreSQL records.
- Order and reservation lookups enforce session/customer ownership.
- Reservation create/cancel requests store a pending proposal. The UI shows exact details; a separate authenticated Confirm action is required for the write. Reject, expiry, stale capacity, ownership mismatch, and replay are checked server-side.
- Human handoff creates and reads a session-scoped ticket.

## Architecture

The API is a layered modular monolith. Streamlit is a separate HTTP-only client. PostgreSQL is the source of truth for operational data and also stores versioned knowledge chunks with pgvector embeddings. Migration, seed, ingestion, and evaluation are explicit operations.

```mermaid
flowchart LR
    Browser[Reviewer browser] --> UI[Streamlit UI]
    UI -->|versioned HTTP| HTTP[FastAPI inbound adapter]
    HTTP --> App[Application use cases and bounded agent]
    CLI[CLI seed/ingest] --> App
    App --> Domain[Domain entities and policies]
    App --> Ports[Application-owned ports]
    Ports -. implemented by .-> DB[SQLAlchemy persistence adapter]
    Ports -. implemented by .-> Embed[Sentence Transformers adapter]
    Ports -. implemented by .-> Parser[Document parser adapter]
    Ports -. implemented by .-> LLM[Gemini or Ollama adapter]
    DB --> PG[(PostgreSQL + pgvector)]
    LLM <-->|provider API or local endpoint| Model[Configured model]
```

The model receives only intent-allowed typed tools. It has no SQL, database, shell, filesystem, arbitrary HTTP, or confirmation tool. Turn, timeout, context, schema, application, and domain checks bound execution. See [architecture and confirmation sequence](docs/architecture.md) and [ADRs](docs/adr/).

## Stack and data model

- Python 3.12, `uv`, FastAPI, Pydantic, SQLAlchemy async, Alembic, PostgreSQL 16/pgvector, Streamlit, Docker Compose.
- Gemini (Google Gen AI SDK) and capability-checked Ollama provider adapters.
- `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, 384-dimensional CPU embeddings.
- Tables: `demo_customers`, `menu_items`, `orders`, `order_items`, `reservations`, `knowledge_documents`, `knowledge_chunks`, `chat_sessions`, `chat_messages`, `pending_actions`, `handoff_tickets`, `audit_events`.
- Money is stored in integer minor units with currency. Business records are owner-scoped. Knowledge is content-hashed/versioned and searched with exact cosine top-K.

```text
app/domain/                 entities and business policies
app/application/            agent, ports, services, tools, use cases
app/adapters/inbound/       FastAPI routes and seed/ingest CLI
app/adapters/outbound/      persistence, embeddings, LLM and parsers
app/bootstrap.py            composition root
ui/                         Streamlit UI and HTTP client only
data/{synthetic,knowledge,eval}/
migrations/                 Alembic schema history
tests/{unit,integration,api,e2e,architecture}/
scripts/                    evaluation and smoke commands
docs/adr/ and docs/*.md     decisions, architecture, evaluation, reports
Dockerfile.api Dockerfile.ui docker-compose.yml Makefile
```

## Run locally

Requirements: Docker with Compose, Python 3.12, and `uv`. The first API build downloads CPU embedding dependencies and may take several minutes.

1. Copy `.env.example` to `.env`. Set a random `POSTGRES_PASSWORD`, matching URL-encoded password in `DATABASE_URL`, and a random `DEMO_API_TOKEN` of at least 32 characters. Keep `.env` private. Set `GEMINI_API_KEY` for Gemini or configure a reachable Ollama endpoint/model.
2. From the repository root:

   ```sh
   docker compose build
   docker compose up -d db
   docker compose run --rm api alembic upgrade head
   docker compose run --rm api python -m app.adapters.inbound.cli.commands seed
   docker compose run --rm api python -m app.adapters.inbound.cli.commands ingest --path data/knowledge
   docker compose up -d api ui
   ```

3. UI: `http://localhost:8501`; API docs: `http://localhost:8000/docs`; liveness/readiness: `/health/live` and `/health/ready`. API/UI ports bind to loopback; PostgreSQL has no host port.
4. Use `docker compose ps` and `docker compose logs --tail=100 api ui db`. `docker compose down` preserves the database volume. `docker compose down -v` deletes its contents. Do not seed or ingest on routine restarts.

Host checks: `uv sync --locked --extra dev --extra rag`, then `uv run pytest -q`, `uv run ruff check .`, `uv run ruff format --check .`, and `uv run lint-imports`. Make shortcuts are in `Makefile`; GNU Make is optional.

## Configuration, API, and tool catalogue

`.env.example` lists database, demo session/token, provider/model, timezone, embedding, retrieval, agent bounds, rate/request limits, action TTL, and CORS settings. The UI reads `API_BASE_URL`, `DEMO_API_TOKEN`, and `DEMO_SESSION_ID` from Streamlit secrets or local environment. Never put credentials in source or image build arguments.

Main routes: `POST /api/v1/chat`, `GET /api/v1/sessions/history`, `POST /api/v1/tools/{tool_name}`, action read/confirm/reject under `/api/v1/actions/{action_id}`, and handoff create/read under `/api/v1/handoffs`. DTOs in `app/adapters/inbound/http/v1/schemas.py` are authoritative.

| Model tool | Operation |
|---|---|
| `search_menu`, `get_menu_item_details` | Structured menu search and exact SKU details |
| `get_order_status`, `get_reservation` | Owner-scoped read operations |
| `check_reservation_availability` | Read-only capacity check |
| `propose_reservation`, `propose_reservation_cancellation` | Pending proposal only |
| `request_human_handoff` | Session-scoped handoff ticket |

Confirmation is a separate API operation and is not registered as a model tool.

## Evaluation

Latest recorded evaluation: `phase7-v1`, 60 curated English/Hindi cases, **2026-12-23T17:34:03Z**, Python 3.12.8 on Windows 11 (`10.0.26300-SP0`), host run against isolated PostgreSQL 16/pgvector; embedding cache warmed by initialization; CPU/RAM/GPU details not captured. Provider/model: N/A; the read-only harness made no LLM calls. Embedding model: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`.

| Metric | Measured value |
|---|---:|
| Recall@5 | 31/37 = 83.78% |
| Deterministic intent routing | 46/60 = 76.67% |
| Tool-selection routing | 27/28 = 96.43% |
| No-answer retrieval abstention | 6/6 = 100% |
| Embedding latency p50/p95 | 33.728/52.186 ms (43 samples) |
| Vector retrieval p50/p95 | 11.730/14.120 ms (43 samples) |
| Retrieval use-case p50/p95 | 46.023/65.659 ms (43 samples) |
| Live model quality, model tool-call accuracy, task completion, full HTTP latency, cost | N/A; not measured |

Retrieval missed 6/37 positive cases and routing missed 14/60. These are small synthetic regression results, not production estimates. See [evaluation definitions and limitations](docs/evaluation.md) and [Phase 7 evidence](docs/phase-7-report.md).

## Security, limitations, demo, and deployment

Synthetic data only. Demo token/session binding is not user identity. Owner-scoped access, typed allow-list tools, separate confirmation, expiry/idempotency checks, and atomic mutation/audit protect writes. User/model/retrieved content is untrusted. Log redaction is not general PII detection.

English and Hindi are intended, but the rule-based router is imperfect. Multilingual embeddings do not guarantee multilingual answer quality. Search is exact vector search without ANN. There is no real POS/reservation integration, payment, staff/admin console, production identity, multi-tenant setup, distributed rate limiter, or verified hosted deployment. Allergy guidance is not medical advice. See [known limitations](docs/known-limitations.md).

Use [the 2–3 minute demo script](docs/demo-script.md). No screenshots are checked in; [screenshot evidence status and capture checklist](docs/screenshots.md) explain the gap. Optional hosted split deployment is documented in [deployment.md](docs/deployment.md). Hosted status: **not deployed**.

## Acknowledgements and résumé evidence

Design inspiration includes [Restaurant-AI](https://github.com/julmeratan/Restaurant-AI), [HutMate-AI](https://github.com/arpanpramanik2003/HutMate-AI), and [GoodFoodsAI](https://github.com/imjr18/GoodFoodsAI), reviewed as prior art for restaurant RAG, tools, and approval flows. No code from those repositories is claimed as incorporated. Components are pinned in `pyproject.toml`/`uv.lock`. References: [multilingual embedding model](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2), [Google Gen AI SDK](https://github.com/googleapis/python-genai), [Gemini function calling](https://ai.google.dev/gemini-api/docs/function-calling), [Ollama API](https://github.com/ollama/ollama/blob/main/docs/api.md), [pgvector](https://github.com/pgvector/pgvector), [FastAPI](https://fastapi.tiangolo.com/), and [Streamlit](https://docs.streamlit.io/). No repository licence has been selected or added.

Final requirement and architecture evidence matrices are in the [Phase 9 report](docs/phase-9-report.md).

Résumé bullets:

- Built a Python/FastAPI/Streamlit restaurant support demo with PostgreSQL/pgvector RAG, typed tools, and confirmation-gated proposals; Recall@5 **83.78% (31/37)** on `phase7-v1` (60 total cases; 2026-12-23).
- Implemented owner-scoped lookups and proposal → confirm/reject writes; the PostgreSQL-backed suite passed **87 tests** in the recorded pre-final-documentation run, and the deployment smoke passed order ownership, proposal rejection/confirmation, and handoff checks. See `docs/phase-9-report.md` for the run context and later Docker storage limitation.
- Measured intent routing at **76.67% (46/60)** and tool-selection routing at **96.43% (27/28 tool-routed cases)**; model tool-call accuracy and task completion remain unmeasured.
- Containerized API/UI and verified local Compose startup; hosted deployment remains **not deployed**.

The README’s suggested CLI paths and acceptance criteria are project targets; the tested commands and current evidence are documented above and in `docs/phase-9-report.md`. The last post-edit full integration rerun and image rebuild were blocked by Docker Desktop’s read-only container metadata store, as recorded in that report.

## Website extension pre-read and repository gap snapshot

Read the four requested documents in full: `README.md`, `PHASE-BY-PHASE-PROMPTS.md`, `WEBSITE-DESIGN-IMPLEMENTATION-SPEC.md`, and `WEBSITE-UI-AND-DEPLOY-PHASE-PROMPTS.md`. This is an initial repository understanding for the upcoming Website Phase 0; it is not the Phase 0 audit deliverable or authorization to implement.

### Existing foundation

- Backend is a Python 3.12 FastAPI modular monolith with domain entities/policies, application use cases and ports, inbound HTTP/CLI adapters, outbound SQLAlchemy/pgvector, document parser, embedding and Gemini/Ollama adapters, and `app/bootstrap.py` composition root.
- PostgreSQL/pgvector migrations and synthetic seed data exist. RAG ingestion is explicit; the online retriever uses multilingual 384-dimensional embeddings, exact cosine search, a relevance threshold, and citation metadata validation.
- The agent uses deterministic intent routing and a bounded provider/tool loop. The typed allow-list supports menu search/details, owner-scoped order/reservation reads, availability, proposal-only reservation create/cancel, and handoff.
- Reservation proposal, reject, confirm, ownership, expiry, idempotency and audit paths exist. Confirmation is a separate API request, not an LLM tool.
- FastAPI exposes liveness/readiness; chat, history, tool dispatch, action read/confirm/reject, and session-scoped handoff create/status routes. Streamlit remains an HTTP-only demo client.
- Docker Compose contains `db`, `api`, and `ui`; CI runs Python checks, PostgreSQL-backed tests, evaluation, and API/UI builds. Current hosted status is not deployed.
- Repository has no `frontend/`, Node package manifest, or frontend lockfile. Existing presentation is Streamlit.

### Website capability and risk snapshot

| Website need | Observed backend state | Gap or architectural risk |
|---|---|---|
| Public menu page with categories and exact menu facts | Menu search/details are typed tools exposed by authenticated `POST /api/v1/tools/{tool_name}`. There is no dedicated public menu/category read endpoint. | Add a read-only menu API/use-case contract before showing operational data in the public page; do not expose tool dispatch as an accidental public catalogue API. |
| Assistant and citations | `POST /api/v1/chat` is synchronous and returns message, language, citations, request ID, optional pending action and handoff state. History is `GET /api/v1/sessions/history`. | No streaming contract. Website should use request/response states unless a separately scoped backend change adds streaming. No endpoint to create arbitrary customer sessions was observed. |
| Order lookup | Available through authenticated typed tool dispatch; ownership comes from server-injected demo context. | Current identity is a shared demo customer/session, not individual customer authentication. A browser-visible shared bearer token would not establish user identity. |
| Reservation journey | Availability/proposal tools and authenticated action read/confirm/reject endpoints exist; writes retain backend confirmation and transaction checks. | UI must map exact DTO/errors and use action status/idempotency safely. No website implementation should claim a write from click state alone. |
| Human handoff | Authenticated create/status routes are present and scoped to the originating demo session. | There is no staff queue/read-all/assign/resolve endpoint or staff view. The queue cannot be implemented as frontend-only state. |
| Staff sign-in and dashboard | No staff identity, role/permission model, staff auth routes, staff-scoped use cases, or staff API endpoints were found in the inspected source/schema. Existing API auth is a shared configured demo bearer token plus a configured demo session ID. | This is the principal backend gap. Staff work requires a deliberate identity/session and role/object-scope design, application ports/use cases, API adapters, audit behavior, tests and likely an ADR before protected staff routes are exposed. Hiding routes in Next.js is not authorization. |
| Next.js transport/deployment boundary | Existing API CORS allows configured origins, with local default for Streamlit; Compose publishes only loopback ports. No browser website or same-origin BFF exists. | Direct browser use would put the shared demo token in an untrusted client context and require explicit CORS/session/abuse decisions. A thin BFF can keep a server-held token out of bundles, but does not create per-user identity or secure staff authorization by itself. Choose only after the real auth contract is designed. |
| Design/template attribution | Design spec selects Warm Premium and names Bistro, Vercel Chatbot and Shadboard as narrow UI references. No template code has been imported. | Before reuse, inspect exact revisions and license/notices and document copied files/changes. Do not assume their licenses or auth/data layers apply to this repository. |
| Staff data and audit activity | Audit records are persisted for backend operations, but no staff-authorized activity API exists. Handoffs are session-owned. | Define the minimum staff-visible fields, actions and record scope on the backend; do not expose raw audit/provider traces or another user's data. |

The selected product direction is a single Warm Premium website with public customer routes (`/`, `/menu`, `/assistant`, `/orders`, `/reservations`, `/about`, `/privacy`) and a separately protected staff workspace. Next.js is a presentation client; FastAPI remains the only business authority. The staff experience is not currently implementable securely with the existing shared demo authentication alone.

No application code, dependencies, database schema, Docker configuration, or frontend files were changed for this pre-read. Existing test results are documented in `docs/phase-9-report.md`; tests were not rerun during this document review. Waiting for the Global Website Build Contract and Website Phase 0 instructions before creating the audit/API map/plan or starting implementation.
