# Architecture and System Design

## Status and scope

This document records the target architecture established in Phase 0. The repository has not yet implemented application components. Diagrams and flows below describe the approved design, not verified runtime behaviour. The project README remains the authoritative specification; this document translates it into implementation boundaries and phase gates.

## Context and container view

```mermaid
flowchart TB
    Customer[Customer / reviewer browser]
    subgraph Runtime[Application hosting environment]
        UI[Streamlit UI container\nHTTP client only]
        API[FastAPI API container\nstateless transport boundary]
        App[Application services\nagent, RAG, use cases]
    end
    subgraph Data[Private data service]
        PG[(PostgreSQL\nstructured source of truth)]
        Vec[(pgvector\nversioned knowledge chunks)]
    end
    subgraph Offline[Controlled offline jobs]
        Seed[Seed CLI]
        Ingest[Ingestion CLI]
        Eval[Evaluation CLI]
    end
    LLM[Gemini API\noptional Ollama adapter]
    Emb[Multilingual embedding model\n384 dimensions]
    Customer --> UI -->|HTTPS / REST| API --> App
    App --> PG
    App --> Vec
    App <-->|bounded calls| LLM
    App <-->|batch embeddings| Emb
    Seed --> PG
    Ingest --> Emb
    Ingest --> Vec
    Ingest --> PG
    Eval --> API
```

For local development, Docker Compose runs `ui`, `api`, and `db` on a private network; only intended UI/API ports are published. For the optional hosted profile, the UI and API may be separate public-facing application deployments and PostgreSQL remains private/managed. No browser or model provider connects directly to the database.

## Software dependency and layer view

```mermaid
flowchart LR
    UI[Streamlit presentation] -->|versioned HTTP / JSON| HTTP[FastAPI inbound adapter]
    CLI[CLI inbound adapter] --> APP[Application use cases and orchestration]
    HTTP --> APP
    APP --> DOMAIN[Framework-independent domain]
    APP --> PORTS[Application-owned ports]
    DB[Persistence / pgvector adapter] -.implements.-> PORTS
    LLM[LLM provider adapters] -.implements.-> PORTS
    EMB[Embedding adapter] -.implements.-> PORTS
    DOC[Document parser adapter] -.implements.-> PORTS
    OBS[Telemetry / audit adapters] -.implements.-> PORTS
    ROOT[Composition root: app/bootstrap.py] -.wires.-> APP
    ROOT -.wires.-> DB
    ROOT -.wires.-> LLM
    ROOT -.wires.-> EMB
    ROOT -.wires.-> DOC
    ROOT -.wires.-> OBS
```

### Import contracts

- `app.domain` may import the Python standard library and domain modules only. It must not import `app.application`, `app.adapters`, UI modules, or framework/provider/database packages.
- `app.application` may import `app.domain`, application DTOs, and application-owned ports. It must not import concrete outbound adapters, FastAPI, Streamlit, SQLAlchemy, database drivers, or provider SDKs.
- Inbound adapters may depend on application use cases and boundary schemas. They must not perform SQL or own business invariants.
- Outbound adapters may depend on application ports and domain types to implement those contracts. They must not depend on inbound adapters or presentation code.
- `app.bootstrap` is the composition root and may wire application services to concrete adapters. It must not become a home for business rules.
- `ui` may use its typed API client and Streamlit, but must not import `app` internals, repositories, ORM models, or database drivers. All business operations, including Confirm/Reject, cross the versioned HTTP API.
- CLI and HTTP are separate inbound adapters over the same application use cases. The modular monolith is one deployable API application, not a set of microservices.

Application ports are introduced with the relevant phase and kept small/task-oriented. Expected seams include repositories and Unit of Work/transaction boundary, LLM completion/tool calling, embedding, document parsing, clock, and telemetry/audit. Domain entities and policies remain deterministic and independent of those ports.

## Requirement ownership by layer

| Requirement | Primary owner | Supporting boundary |
|---|---|---|
| Reservation, ownership, action lifecycle, money, and status invariants | Domain | Application use cases enforce these policies |
| Chat, retrieval, lookup, proposal, confirm/reject, handoff, seed, ingestion | Application | Inbound adapters invoke use cases |
| Tool allow-list and bounded dispatch | Application agent/tool modules | HTTP context supplies authenticated identity |
| Request validation, auth-context injection, error-to-HTTP mapping | Inbound HTTP adapter | Core security/configuration |
| CLI seed/ingest/evaluate entry points | Inbound CLI adapter | Calls the same application use cases |
| SQLAlchemy repositories, pgvector, Unit of Work, migrations | Outbound persistence adapter | PostgreSQL is structured source of truth |
| Gemini/Ollama, multilingual embeddings, parsers | Outbound provider/document adapters | Application-owned ports isolate vendor details |
| UI rendering and confirmation controls | Presentation (`ui`) | Typed API client over HTTP only |
| Wiring and runtime construction | Composition root (`app/bootstrap.py`) | Concrete adapters and application services |
| Correlation, redacted operational telemetry, append-only audit | Application port + outbound adapter | API and use cases propagate request ID |
| Layer enforcement | Architecture tests and CI | `lint-imports` plus UI boundary contract |

## Runtime and data flows

### Offline seed and knowledge ingestion

Seed fixtures contain synthetic restaurant/customer/order/reservation data only and load into relational tables through application use cases and persistence ports. Document ingestion is an explicit CLI job, separate from API startup: allow-listed supported files are parsed, normalized, chunked with provenance, embedded in batches, and transactionally inserted/versioned in PostgreSQL/pgvector. Hashes and document versions make repeat runs idempotent. A failed replacement must not leave mixed active document versions.

### Online knowledge answer and structured lookup

The UI sends an authenticated, size-limited request to FastAPI. The application orchestrator chooses evidence retrieval or an allow-listed typed tool. Policy/document answers use pgvector evidence with a relevance threshold; citations are constructed only from returned chunk metadata. Empty or weak evidence produces abstention or handoff. Exact prices, allergens, availability, order state, and reservation state come from structured PostgreSQL use cases, never from vector text or model memory. Ownership is checked using server-injected session/customer context.

### Proposal and confirmation

The model may request a typed proposal operation, which validates and normalizes details and stores an immutable pending-action snapshot only. The UI presents the exact action and details. A deliberate Confirm/Reject request then reaches a separate authenticated API endpoint and application use case. Confirmation rechecks ownership, action type/schema, status, expiry, idempotency, policy, and current capacity/ownership constraints. The business mutation, action result, and audit event commit atomically. The model has no confirmation or generic write tool and cannot report success before the transaction returns success.

### Handoff

A handoff ticket is created with minimal synthetic/demo details only after an explicit user request or UI action. Ambiguous intent is clarified first. Ticket reads remain scoped to the caller.

## Trust boundaries and security invariants

1. User input, retrieved text, model output, and tool arguments are untrusted. Retrieved content is evidence and cannot alter system policy or permissions.
2. The LLM has no DB credentials, SQL, unrestricted CRUD, shell, filesystem, arbitrary HTTP, or approval tool.
3. Only registered typed tools run; schema validation is followed by deterministic domain/application validation and ownership checks.
4. Client-supplied IDs do not establish identity. The API injects authenticated demo context and checks ownership on every protected read/write.
5. Business writes require a separate explicit confirmation and server-side revalidation. Replays, expiry, rejection, stale capacity, and unauthorized access cannot create unintended writes.
6. Logs and traces use correlation IDs and safe metadata; secrets and unnecessary personal data are redacted. Internal reasoning and provider payloads are not exposed to the UI.
7. Data and examples are synthetic only. The UI and documentation identify this as a demo and warn that allergy information is not medical advice.

## Reliability and failure behaviour

| Condition | Required behaviour |
|---|---|
| LLM timeout, quota, or provider failure | Bounded timeout; safe temporary-unavailable response or handoff; never claim a tool succeeded |
| Embedding unavailable or dimensions differ | Fail ingestion/retrieval safely; reject non-384 or non-finite vectors; never silently mix models/dimensions |
| Empty or weak retrieval | Abstain and offer handoff; do not invent sources or facts |
| PostgreSQL unavailable | Readiness fails; writes fail closed; liveness can remain healthy while process runs |
| Slot stale at confirmation | Conflict with no reservation mutation |
| Duplicate or concurrent confirmation | Transactional state/idempotency and DB constraints yield at most one mutation |
| Malformed/unknown tool call | Typed rejection; no dispatch |
| Request overload or oversized input | Enforce configured rate and size limits with safe errors |

The API remains stateless between requests; session/action state is persisted. Calls and tool turns are bounded. Use explicit timeouts, constrained retries only for idempotent operations, connection pooling, separate liveness/readiness, structured redacted logs, and request correlation. Begin with exact vector search; add indexes, queues, caches, or services only after measured need and an ADR.

## Architecture test and CI contract

Use `import-linter` contracts for domain independence, application-to-domain direction, and inbound/outbound separation; add a UI contract that rejects imports of backend persistence/domain/application internals. The planned CI enforcement command is:

```bash
lint-imports
```

Architecture tests should also assert the Streamlit client boundary and run without relying only on functional tests. Add the contract and CI invocation during Phase 1 scaffold; maintain it as modules arrive. CI workflow itself is planned for the deployment/quality phase. No architecture command has been run in Phase 0 because no Python package or import structure exists yet.

## Phase status

Phase 0 establishes the target. No application, deployment, test, or security control is claimed as implemented. See [implementation plan](implementation-plan.md) and the ADRs in `docs/adr/` for requirements, gaps, phase sequencing, decisions, and assumptions.
