# Phase 9 — Portfolio preparation and documentation review

## Outcome

Completed the final documentation and evidence review. README, architecture reference, evaluation summary, demo script, known limitations, and screenshot evidence status now describe implemented behavior and measured results. No licence was added because the owner has not selected one. No public deployment or production-readiness claim is made.

## Requirement-to-evidence matrix

| Requirement | Implementation/document evidence | Verification evidence | Status / limitation |
|---|---|---|---|
| Grounded policy retrieval and citations | `app/application/use_cases/retrieve_knowledge.py`, `app/application/services/citations.py`, `app/application/agent/orchestrator.py`, `data/knowledge/` | `tests/unit/application/test_citations.py`, `tests/integration/test_knowledge_retrieval.py`, `tests/e2e/test_core_journeys.py`; retrieval results in `docs/evaluation.md` | Implemented. Live provider answer quality is not measured. |
| Exact structured menu facts | `app/application/use_cases/search_menu.py`, `get_menu_item_details.py`, `app/application/tools/registry.py`, `app/adapters/outbound/persistence/orm_models.py` | `tests/unit/application/test_knowledge_use_cases.py`, `tests/e2e/test_core_journeys.py`; demo lookup in `docs/demo-script.md` | Implemented from synthetic relational data. |
| Owner-scoped order/reservation reads | `app/application/use_cases/get_order_status.py`, `get_reservation.py`, persistence repositories and authenticated context | `tests/unit/application/test_owner_scoped_lookups.py`, `tests/integration/test_phase4_write_safety.py`, `tests/e2e/test_core_journeys.py` | Implemented for configured demo session/customer. Demo token is not user identity. |
| Typed allow-list and bounded agent | `app/application/tools/{registry,schemas,context}.py`, `app/application/agent/{intent_router,orchestrator}.py`, `app/core/config.py` | typed-registry/agent unit tests; import contracts; CI run below | Implemented with max tool turns, context and request timeout. Routing is rule-based and imperfect. |
| Proposal → explicit confirm/reject | `app/application/use_cases/{propose_reservation,propose_reservation_cancellation,confirm_pending_action,reject_pending_action}.py`, `app/adapters/inbound/http/v1/conversation.py`, `ui/streamlit_app.py` | `tests/unit/application/test_reservation_write_safety.py`, `tests/integration/test_phase4_write_safety.py`, `tests/e2e/test_core_journeys.py`; final local smoke | Implemented. Model cannot call confirmation. |
| Human handoff | `app/application/use_cases/request_human_handoff.py`, `get_handoff_status.py`, HTTP routes and UI | `tests/e2e/test_core_journeys.py`; final local smoke | Ticket workflow implemented; no staff inbox UI. |
| Migration, seed, ingestion and persistent model | `migrations/`, `data/synthetic/demo.json`, `data/knowledge/`, `app/adapters/inbound/cli/commands.py` | Final migration, seed, and ingestion recorded below; `tests/integration/` | Explicit operations; no seed/ingest on restart. |
| Evaluation claims | `data/eval/phase7-v1.json`, `scripts/evaluate_phase7.py`, `docs/evaluation.md` | Run `2026-12-23T17:34:03Z`; 60 cases; actual values below | Retrieval/router only. LLM quality, model tool arguments, task completion, full HTTP latency and cost are N/A. |
| Local deployment and operations | `Dockerfile.api`, `Dockerfile.ui`, `docker-compose.yml`, `docs/deployment.md` | Local Compose API/UI/DB healthy; image builds passed; host smoke passed | Local only. Hosted deployment is not deployed. |
| Portfolio walkthrough | `docs/demo-script.md`, `docs/known-limitations.md`, `docs/screenshots.md` | Script is documented; API workflow checks passed | No screenshots checked in; browser capture unavailable here. |

## Architecture conformance matrix

| Principle | Implementation | Tests/checks | Evidence and accepted limitation |
|---|---|---|---|
| Domain depends only inward | `app/domain/`; application ports/use cases depend on domain | import-linter `Domain is independent`; final AST import scan | Passed. Domain contracts do not prove business rules complete. |
| Application owns ports; no concrete outbound/framework/provider leakage | `app/application/ports/`; concrete implementations in `app/adapters/outbound/` | import-linter `Application depends inward`; final package import scan | Passed. The composition root and tool registry are intentionally application-level abstractions; runtime wiring remains in `app/bootstrap.py`. |
| Inbound and outbound adapters remain separate | `app/adapters/inbound/`, `app/adapters/outbound/`, `app/bootstrap.py` | import-linter `Adapters do not depend on each other` (explicit CLI→composition-root exception) | Passed. The CLI imports the composition root by documented exception. |
| UI only uses HTTP and has no DB/backend imports | `ui/api_client.py`, `ui/streamlit_app.py` | `tests/architecture/test_import_boundaries.py` | Passed. UI contract is a static import check, not a full browser security audit. |
| HTTP routes do not bypass application for persistence | `app/adapters/inbound/http/v1/{conversation,health,tools}.py` | route import AST check in `tests/architecture/test_import_boundaries.py`; e2e routes | Passed. Routes do DTO conversion, status mapping and orchestration; business invariants are in application/domain. |
| Provider SDK stays in outbound adapters | `app/application/ports/llm_provider.py`; `app/adapters/outbound/llm/{gemini,ollama}.py` | final application package scan; import-linter layering; provider adapter unit tests | Passed. No provider-specific SDK object is part of public DTOs. |
| Agent/tool execution is bounded and allow-listed | `app/application/agent/orchestrator.py`, `app/application/tools/registry.py`, config | unit tests for agent and typed registry; source review | Passed. Loop bound is `max_tool_turns + 1` and wrapped by timeout. In-process rate limits are not shared across replicas. |
| Confirmation is independent from model/tool dispatch | proposal use cases, confirm/reject routes, `ui/streamlit_app.py` | write-safety integration tests and e2e journey tests | Passed. No generic write tool or model confirmation tool exists. |
| Deployed topology matches modular monolith | API container + UI client + private PostgreSQL/pgvector | Compose health checks, local container inspection, `docs/deployment.md` | Local topology verified; hosted topology remains a plan, not a deployment. |

## Evaluation record

Final review rerun: `phase7-v1`, 60 cases, UTC `2026-12-23T17:34:03Z`; Python 3.12.8, Windows 11 `10.0.26300-SP0`, host process connected to isolated PostgreSQL 16/pgvector Compose DB; embedding model cache warmed by DB initialization. CPU/RAM/GPU were not captured. Provider/model and cost are N/A because this harness makes no LLM calls.

| Metric | Result |
|---|---:|
| Recall@5 | 31/37 = 83.78% |
| Deterministic intent routing | 46/60 = 76.67% |
| Tool-selection routing | 27/28 = 96.43% |
| No-answer retrieval abstention | 6/6 = 100% |
| Embedding p50/p95 | 33.728/52.186 ms (43 samples) |
| Vector retrieval p50/p95 | 11.730/14.120 ms (43 samples) |
| Retrieval use-case p50/p95 | 46.023/65.659 ms (43 samples) |
| Live LLM/citation quality, model tool-call accuracy, task completion, full HTTP latency, cost | N/A; 0 relevant harness samples |

Latest generated machine-readable report is `reports/evaluation-phase7-v1-20261223T173403Z.json`; `reports/` is git-ignored. Metrics and context are transcribed above and in the tracked `docs/evaluation.md`. Do not treat retrieval/tool-selection routing accuracy as model tool-call accuracy.

## Final local checks

Commands ran on 2026-12-23 from the working tree. A unique `phase9final` Compose project and fresh volume were used.

| Check | Exact result |
|---|---|
| `docker compose ... run --rm api alembic upgrade head` | Passed; revisions `0001_initial_schema` and `0002_knowledge_document_versions` applied. |
| Explicit synthetic seed | Passed: 2 customers, 14 menu items, 6 orders, 6 reservations, 1 session. |
| Explicit ingestion | Passed: 7 scanned/ingested documents, 22 chunks, 0 skipped files, 0 errors; configured Sentence Transformers model. |
| `alembic check` | Passed: “No new upgrade operations detected.” |
| `uv run pytest -q` against PostgreSQL/pgvector before final docs-only edits | Passed **87 tests**, 1 upstream Starlette deprecation warning, 24.66 seconds on the isolated host-published DB. |
| Ruff lint / format, `uv lock --check`, `lint-imports` | All passed; Ruff said “All checks passed!”, 126 files formatted, 3 import contracts kept. |
| Scoped mypy | Passed: “Success: no issues found in 7 source files.” |
| Full API and UI Docker builds | Passed before final docs-only edits. A repeat after the last README edit was blocked by Docker Desktop's read-only container metadata store; see final gate note below. API/UI containers had previously started healthy as non-root `app`; DB healthy. |
| Compose config | `docker compose -p phase9final config --quiet`: passed. |
| `scripts/smoke_test.py` | Liveness HTTP 200; readiness HTTP 200. |
| `scripts/deployment_smoke.py --skip-provider-chat` | Passed liveness/readiness, owner-scoped order status, rejected proposal, confirmed proposal, and handoff. Provider chat/citations explicitly skipped due absent provider credentials. The synthetic reservation created by this smoke was deleted afterward. |
| Architecture AST scan | Passed: no domain→application/adapter imports or application→outbound/provider/framework imports. `rg` review found the bounded agent loop and a bounded rate-window cleanup loop; no `while True`. |
| Tracked-file hygiene | No tracked secret/cache/model-weight filename matches; targeted credential/private-key/DB-URL scan no matches; no TODO/FIXME/TBD/“coming soon” matches in implementation/docs. |
| Markdown local links | Passed after replacing two machine-absolute links in the historical Phase 3 report. |

The first local deployment-smoke invocation stopped before requests because its session environment value was empty. It was rerun with the documented synthetic session ID and passed the checks above. No claim is based on the failed invocation.

After the final README-only edit, the final gate was rerun. The no-DB host invocation produced 77 passed/10 skipped as expected when integration configuration was absent. A configured repeat produced 77 passed and 10 PostgreSQL integration failures because Docker Desktop failed while recreating the isolated DB: `commit failed: write .../metadata.db: read-only file system`; the formerly published host DB port was no longer available. The same full suite had already passed 87/87 locally before that storage failure, and GitHub Actions run 51393484853 passed the full suite on the same application code. Lint, type, import, Markdown-link, and Compose config passed after the documentation edit. An API/UI rebuild was attempted after the last README edit and was blocked by the same read-only metadata store, so the earlier successful builds do not include that final README text. This infrastructure failure is recorded rather than reported as a passing final rerun.

## CI evidence

GitHub Actions [run 51393484853](https://github.com/Prishu-04/Restaurant-AI-Agent-with-RAG-and-Tool-Callin/actions/runs/51393484853) completed successfully at `2026-12-23T17:26:04Z` on code commit `b0c3caba8a1e12ff346b81f3fa8e0ee02298c3e1`. It completed PostgreSQL service startup, migrations, repeated seed and ingestion, Alembic schema check, Ruff lint/format, lock-backed sync, import contracts, scoped mypy, security and architecture tests, full pytest, evaluation, API/UI Docker builds, and Compose configuration. Phase 9 documentation edits were made after this run; local checks above cover the final working tree. No code behavior changed in Phase 9.

## Screenshot and deployment status

No screenshots are checked in. A live UI screenshot cannot be honestly produced from this session because no interactive browser capture tool is available. `docs/screenshots.md` records the states to capture manually and the exact privacy requirements. Local API/UI container health was verified. Hosted deployment: **not deployed**. Model-backed chat/citation was not verified in the final smoke because no provider credential was configured.

## Remaining gaps and next steps

1. Capture and review genuine synthetic UI screenshots and record a provider-backed demo only after a live run; do not infer model answer quality from the offline evaluation.
2. Improve and remeasure the 6/37 retrieval misses and 14/60 intent misses using a versioned set.
3. If hosting is pursued, configure private managed pgvector, TLS, secrets, quotas/backups, run release migrations, then pass all live smoke journeys before changing deployment status.
4. Select a repository licence only after the owner decides the intended terms; none is included.
5. Consider distributed rate limiting, staff handoff UI, real identity/multi-tenancy, and production integrations only as separately scoped work.

Phase 9 portfolio preparation is complete. Stop here; these remaining items are explicitly outside the completed claims above.
