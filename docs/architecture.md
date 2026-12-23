# Architecture and System Design

## Status and scope

Phase 0 recorded the target design. Phase 1 established the package/configuration and local-container foundation. Phase 2 added migration-managed persistence, owner-scoped lookups, and synthetic seed. Phase 3 adds offline document ingestion and online evidence retrieval. LLM conversation orchestration and reservation writes remain out of scope.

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

### Implemented modules

- `app/domain/` contains framework-independent business entities, enums, and exceptions.
- `app/application/ports/` declares readiness, structured repository, seeder, Unit of Work, document parser, embedding, and knowledge persistence contracts. Application services own chunking, retrieval thresholding, and citation formatting.
- `app/adapters/inbound/http/` owns FastAPI routes, request correlation middleware, and transport error mapping. Routes invoke application use cases.
- `app/adapters/outbound/persistence/` owns the SQLAlchemy async engine/session factory, ORM mappings, relational repositories, exact pgvector queries, Unit of Work, idempotent seed adapter, and readiness adapter.
- `app/adapters/outbound/documents/` owns the allow-listed Markdown, TXT, CSV, JSON, PDF, and DOCX parsers. `app/adapters/outbound/embeddings/` owns the lazy Sentence Transformers CPU adapter.
- `app/bootstrap.py` builds settings, engine, port implementation, use cases, and lifecycle cleanup. No global mutable service singleton is used.
- `ui/` owns Streamlit rendering and an HTTPX API client. It imports no backend modules and has no database driver.

### Import contracts

- `app.domain` may import the Python standard library and domain modules only. It must not import `app.application`, `app.adapters`, UI modules, or framework/provider/database packages.
- `app.application` may import `app.domain`, application DTOs, and application-owned ports. It must not import concrete outbound adapters, FastAPI, Streamlit, SQLAlchemy, database drivers, or provider SDKs.
- Inbound adapters may depend on application use cases and boundary schemas. They must not perform SQL or own business invariants.
- Outbound adapters may depend on application ports and domain types to implement those contracts. They must not depend on inbound adapters or presentation code.
- `app.bootstrap` is the composition root and may wire application services to concrete adapters. It must not become a home for business rules.
- `ui` may use its typed API client and Streamlit, but must not import `app` internals, repositories, ORM models, or database drivers. All business operations, including Confirm/Reject, cross the versioned HTTP API.
- CLI and HTTP are separate inbound adapters over the same application use cases. The modular monolith is one deployable API application, not a set of microservices.
- The CLI entry point reaches `app.bootstrap` to obtain wired use cases; this composition-root edge is the one explicit exception in the inbound/outbound independence contract. CLI command logic itself remains transport-only.

Application ports are introduced with the relevant phase and kept small/task-oriented. Implemented seams include `DatabaseReadiness`, typed repositories, `DemoDataSeeder`, `UnitOfWork`, `DocumentParser`, `EmbeddingProvider`, and `KnowledgeRepository`. The composition root supplies a fresh Unit of Work per operation and one lazy embedding model per application container. Domain entities and policies remain deterministic and independent of parser, vector, and model SDK types.

For Phase 3, `DocumentParser` and `EmbeddingProvider` are application-owned ports implemented by outbound adapters. `KnowledgeRepository` hides persistence; pgvector operators and SQLAlchemy expressions stay inside the outbound persistence adapter. Chunking, minimum-score handling, and citation formatting stay in application services/use cases. Retrieval evidence is a plain typed value and contains no ORM/vector SDK objects.

## Relational model and transaction policy

PostgreSQL is the source of truth for structured operational records. The migration creates `demo_customers` as the synthetic ownership root plus the specified `menu_items`, `orders`, `order_items`, `reservations`, `knowledge_documents`, `knowledge_chunks`, `chat_sessions`, `chat_messages`, `pending_actions`, `handoff_tickets`, and `audit_events` tables. `knowledge_chunks.embedding` is PostgreSQL `vector(384)`; vector rows are retrieval evidence, not live operational truth.

Prices and stored order unit prices use integer minor units plus a three-letter currency. Timestamps use timezone-aware PostgreSQL `timestamptz`; fixture timestamps include explicit UTC offsets. Primary and foreign keys, unique SKU/order/reservation codes, document version/chunk uniqueness, idempotency uniqueness, positive item quantities, nonnegative prices, allowed status checks, and owner/time/status indexes are declared in ORM metadata and the initial Alembic migration. JSONB stores allergens/tags, proposal payloads/results, and metadata.

`alembic upgrade head` is the only schema creation path; deployed/runtime code does not call `metadata.create_all()`. Read-only use cases run inside a Unit of Work and roll back/close their session on exit. A write-capable use case must call the explicit UoW commit; related records should share that transaction. The Phase 2 seed operation runs all fixture merges in one transaction. `alembic downgrade` is destructive schema rollback and the initial downgrade drops project tables; it does not remove the shared `vector` extension. Back up data before a production migration rollback. No production reset endpoint exists.

Repository owner lookups include both stable record code/ID and the authenticated customer/session owner in the SQL predicate. Missing and foreign-owned order/reservation records map to the same domain `ResourceNotFound` result. Model/user text is bound as query data through SQLAlchemy expressions and never interpolated as SQL syntax.

The seed command is `python -m app.adapters.inbound.cli.commands seed`. It uses fixed synthetic UUIDs and stable codes and performs repeatable merges. The demo session belongs to Demo Guest A; Demo Guest B owns separate orders and reservations for isolation tests. Four self-authored policy files and small evaluation JSONL files are supplied; Phase 3 performs document ingestion. Do not delete the named Compose volume for normal shutdown. For a deliberate local wipe only, `docker compose down -v` removes the volume; then rerun migration and seed.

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

Seed fixtures contain synthetic restaurant/customer/order/reservation data only and load into relational tables through application use cases and persistence ports. Document ingestion is an explicit CLI job, separate from API startup: `ingest --path` discovers files under the requested path, skips unsupported extensions and symlinks, parses supported content, builds section/paragraph-aware chunks, hashes original file bytes, batches chunks through the shared embedding adapter, and writes each document version in one database transaction. `--dry-run` performs discovery, parsing, hashing, and chunking without loading the model or writing rows. `--report` emits counts, skipped paths, parse/embed/store errors, model name, duration, and hashes. A malformed file is recorded and does not prevent later files from being processed.

The parser preserves source-relative name, normalized document type, language, section, PDF page where available, and frontmatter/embedded metadata such as effective date and source version label. Version numbers are monotonic per source. Re-ingesting an unchanged hash is a no-op; changed content marks the prior document version inactive and inserts the new document and all chunks in the same transaction. Old chunks remain attached to their inactive version for provenance but are excluded from search. Chunk and document IDs are stable UUIDv5 values within a source/version. Chunk size and overlap are configurable; CSV/JSON/DOCX rows and Markdown/DOCX policy bullets remain atomic even when they exceed the preferred size.

### Online knowledge answer and structured lookup

Online retrieval embeds a query with the same configured model, then asks the persistence adapter for exact cosine-distance top-K matches among active chunks. Optional filters are restricted to bound metadata predicates. The application filters scores below the configured minimum and returns `RetrievalResult(sufficient=false, evidence=[])` when no item qualifies. Each result carries chunk ID/text, score, source name, section, page, language, version, and content hash. Citation formatting accepts only returned evidence values; no answer component exists in this phase. Retrieved documents, including adversarial text, are evidence data and never system instructions. Structured operational facts continue to come from relational use cases.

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
| Unsupported format, malformed file, or unreadable page | Skip unsupported extensions; record supported-file parse failures in the report and continue with later files |
| Failed document replacement | Roll back the whole document transaction so the previous active version stays searchable |
| Empty or weak retrieval | Abstain and offer handoff; do not invent sources or facts |
| PostgreSQL unavailable | Readiness fails; writes fail closed; liveness can remain healthy while process runs |
| Slot stale at confirmation | Conflict with no reservation mutation |
| Duplicate or concurrent confirmation | Transactional state/idempotency and DB constraints yield at most one mutation |
| Malformed/unknown tool call | Typed rejection; no dispatch |
| Request overload or oversized input | Enforce configured rate and size limits with safe errors |

The API remains stateless between requests; session/action state is persisted. Calls and tool turns are bounded. Use explicit timeouts, constrained retries only for idempotent operations, connection pooling, separate liveness/readiness, structured redacted logs, and request correlation. Begin with exact vector search; add indexes, queues, caches, or services only after measured need and an ADR.

## Architecture test and CI contract

`import-linter` contracts enforce domain independence, application-to-domain direction, and inbound/outbound separation. A pytest AST contract also rejects UI imports of backend internals and DB libraries. The CI enforcement command is:

```bash
uv run lint-imports
```

Run `uv run pytest -q` for architecture and starter API tests. The workflow is `.github/workflows/ci.yml`. These are initial foundation checks and do not prove future modules conform unless their import contracts remain maintained.

## Phase 3 status and limitations

Implemented: the Phase 1 and 2 foundations plus allow-listed document parsers, configurable section-aware chunking, lazy batched 384-dimensional embeddings, content-hash/version ingestion, exact cosine top-K search, metadata filters, sufficiency results, metadata-only citation formatting, reportable CLI ingestion, multilingual retrieval fixtures, and Recall@K evaluation. LLM conversation orchestration, public chat, and reservation writes are intentionally not implemented. Search starts with exact cosine distance; no ANN index is present. The measured baseline is recorded in `data/eval/retrieval-baseline.json`.
