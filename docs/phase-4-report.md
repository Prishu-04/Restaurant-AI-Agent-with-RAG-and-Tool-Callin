# Phase IV — Domain workflows and typed tool registry

## Scope and architecture evidence

Phase IV implements domain workflows and the typed tool registry. No LLM provider dependency or provider orchestration was added.

- Domain policies cover menu query/SKU rules, order status projections, reservation party/time/capacity/cancellation rules, pending-action allow-list/lifecycle, and minimal handoff validation.
- `ToolRegistry` exposes exactly `search_menu`, `get_menu_item_details`, `get_order_status`, `get_reservation`, `check_reservation_availability`, `propose_reservation`, `propose_reservation_cancellation`, and `request_human_handoff`. Every entry has strict Pydantic argument and result schemas. Unknown fields, malformed codes, invalid timestamps, and impossible party sizes are rejected.
- Registry handlers call application use cases only. They do not call repositories or persistence directly. Owner IDs are absent from argument schemas.
- The HTTP inbound adapter validates the demo bearer token and resolves a session to its customer through `AuthenticateDemoSession`. That server-created context is passed to tools and approval use cases.
- `ConfirmPendingAction` is a distinct API-only application use case and is absent from the tool registry. Proposals and rejection update pending-action state and audit data only; reservation writes are performed only by confirmation.
- The persistence adapter locks pending action rows for confirmation replay, locks owned reservations during cancellation, serializes capacity checks with a PostgreSQL transaction advisory lock, and persists the business mutation, executed result, and audit event in one Unit of Work transaction.
- `lint-imports` passes all three dependency contracts. The proposal and approval sequence diagram is in `docs/architecture.md`.

## Write-safety test results

Local tests passed for proposal-only behavior, single reservation creation on confirmation, replay returning the original result without another reservation or execution audit, rejection without a business-record write, expired action handling, stale-capacity rejection without commit, and session-scoped authenticated tool context. Schema tests cover extra fields, bad codes, naive timestamps, invalid party size, and idempotency-key shape.

The full local suite result is **50 passed, 8 skipped**. The skipped tests require PostgreSQL/pgvector. A PostgreSQL integration test for concurrent capacity confirmation is included and asserts that, when only one proposal fits, exactly one reservation and one execution audit commit.

The database integration tests could not run in this environment: Docker failed to read a pgvector image blob with an `input/output error`. Therefore the PostgreSQL concurrency test is implemented but not claimed as executed. No live database race result is reported.

## Verification

- Ruff check and format check passed.
- `lint-imports` passed all 3 contracts.
- `uv lock --check` passed; Phase IV adds no provider or new package dependency.
- No schema migration was required; the existing pending action, reservation, handoff, session, and audit tables support these workflows.

