# Phase 0 Repository Audit and Implementation Plan

## Audit snapshot

The workspace is a minimal project repository, not an existing application. `README.md` and `.gitignore` are tracked. `PHASE-BY-PHASE-PROMPTS.md` exists locally and is ignored by `.gitignore`; it is user-provided working context and was preserved. Git status was clean before Phase 0 edits. No `AGENTS.md` was found.

No `pyproject.toml`, requirements/lock file, `.env.example`, Dockerfile, Compose file, Makefile, CI workflow, `app/`, `ui/`, migrations, tests, or existing `docs/` were present. Consequently there is no running behaviour, dependency graph, environment configuration, or test evidence to preserve or verify. The README and phase prompt pack are the complete available project specification.

## Gap matrix

| Requirement | Current state | Files involved | Risk | Phase |
|---|---|---|---|---|
| Clean/Hexagonal modular-monolith structure and dependency direction | Specified in README; no source structure exists | `app/`, `ui/`, `docs/architecture.md` | High: accidental framework/business coupling | 1, then enforced throughout |
| Explicit composition root and application-owned ports | Not implemented | `app/bootstrap.py`, `app/application/ports/` | High: hidden dependencies and circular imports | 1 foundation; expanded with each capability |
| Python 3.12 package, pinned dependencies, quality tooling | No manifest or lock file | `pyproject.toml`, lock file, CI | Medium: unreproducible setup | 1 |
| Settings, redacted structured logs, request IDs, safe errors | No implementation/config template | `app/core/`, `.env.example` | High: secret leakage or unsafe failures | 1 |
| FastAPI liveness/readiness and Compose DB/API/UI | No API or containers | `app/main.py`, Dockerfiles, Compose, Makefile | High: no reproducible runtime | 1 |
| PostgreSQL/pgvector schema, migrations, ownership model | No database code or migrations | `app/domain/`, outbound persistence, `migrations/` | High: unsafe or inconsistent records | 2 |
| Deterministic synthetic seed data and fixtures | None | `data/synthetic/`, CLI, tests | High: cannot reproduce/demo isolation | 2 |
| Separate ingestion, provenance, 384-D multilingual embeddings, retrieval and citations | No pipeline or knowledge corpus | `app/application/rag/`, outbound adapters, `data/knowledge/` | High: unsupported answers or fabricated citations | 3 |
| Exact structured menu/order/reservation read tools and proposal-only writes | None | Domain/application agent and use cases | Critical: invented facts or unintended writes | 4 |
| Confirmation ownership, expiry, idempotency, revalidation, atomic audit | None | Application approval use case, persistence UoW | Critical: duplicate/unauthorized mutation | 4 |
| Gemini provider abstraction and bounded multilingual orchestration | None | Application LLM port/agent; outbound provider adapter | High: unsafe tool dispatch or unbounded provider use | 5 |
| Versioned authenticated API and Streamlit HTTP-only UI | None | Inbound HTTP, `ui/` API client | High: identity confusion or UI bypassing API | 6 |
| Evaluation, security regression, telemetry and performance evidence | No dataset, tests, or reports | `tests/`, `data/eval/`, `reports/`, docs | High: unsupported quality claims | 7 |
| Architecture import contracts and CI enforcement | No tests or CI | `tests/architecture/`, `pyproject.toml`, `.github/workflows/ci.yml` | High: boundaries can drift unnoticed | Contract scaffold Phase 1; CI gate Phase 7/8 |
| Reproducible local deployment and optional hosted deployment | None | Docker/Compose, CI, deployment docs | Medium: incomplete or misleading demo | 1 and 8 |
| Final requirement-to-evidence matrix, demo, limitations, portfolio polish | None | README and `docs/` | Medium: claims may exceed evidence | 9 |

## Locked boundaries and requirement ownership

The domain owns deterministic entities, value objects, policies, state transitions, and errors. Application owns use cases, orchestration, DTOs, ports, typed tool dispatch, retrieval/citation orchestration, and transaction coordination. FastAPI and CLI are inbound adapters. SQLAlchemy/pgvector, model/embedding clients, parsers, and telemetry are outbound adapters. `app/bootstrap.py` is the composition root. Streamlit is presentation and calls the versioned API over HTTP only.

Specific requirement-to-layer mapping and import rules are recorded in [architecture.md](architecture.md). Core ports are expected for persistence/repositories and Unit of Work, LLM, embeddings, document parsing, clock, and telemetry where they provide a useful seam. Concrete provider types must not leak inward.

## Phased dependency plan

| Order | Phase | Depends on | Deliverable / gate |
|---|---|---|---|
| 0 | Repository audit and architecture lock | README and prompt pack | This gap matrix, architecture record, ADR set, risks and phase plan; no features |
| 1 | Scaffold, config, logging, local infrastructure | Phase 0 | Runnable API/UI/DB skeleton, composition root and initial import contract, truthful health, reproducible containers |
| 2 | Schema, migrations, synthetic data and ownership | Phase 1 | Migrated source of truth, idempotent seed, repository/ownership evidence |
| 3 | Ingestion, embeddings, retrieval and citations | Phase 2 | Offline ingestion and evidence-first retrieval with measured multilingual cases |
| 4 | Domain services, tools and approval writes | Phase 2 (and Phase 3 only for knowledge tool integration) | Deterministic read tools and safe proposal/confirm/reject lifecycle, no LLM dependency |
| 5 | Provider adapters and agent orchestration | Phases 3 and 4 | Bounded Gemini-first orchestration, fake-provider tests, no confirm tool |
| 6 | API and Streamlit end-to-end experience | Phases 1–5 | Authenticated journeys, separate confirmation endpoints, HTTP-only UI |
| 7 | Evaluation, security, observability, performance | Phases 2–6 | Curated evaluation and regression/security evidence with real measurements |
| 8A | Local Compose, CI and deployment verification | Phases 1–7 | Clean-checkout local stack, CI architecture/quality gates, smoke evidence |
| 8B | Optional hosted deployment | 8A plus user-controlled host credentials and explicit deployment authorization | Verified hosted journeys only; otherwise document as not deployed |
| 9 | Portfolio/documentation polish | Verified implementation and reports | Requirement-to-evidence matrix, demo/limitations docs, final claims backed by evidence |

The smallest deadline-oriented vertical slice (target 24 December 2026) is synthetic seed data; English/Hindi policy retrieval with real citations; one exact read-only order lookup; reservation availability; proposal/reject/confirm with ownership, idempotency and tests; a Streamlit UI over FastAPI; explicit handoff; and local Compose startup/health/smoke evidence. Keep Gemini as the initial LLM provider if credentials are available locally; hosted deployment is stretch. Do not trade away write safety or evidence to broaden scope.

## Risks and assumptions

- **No implementation baseline:** every feature and runtime property is still unimplemented. The supplied README is treated as the specification, not proof of delivery.
- **Deadline compression:** full scope is unlikely to fit a one-day window; prioritize the vertical slice and state all deferred work honestly.
- **Provider credentials:** a Gemini API key may be needed for live Phase 5/6 demos. Keep it in a local ignored environment file or deployment secret manager; never send it in chat. Fake-provider tests and scaffold work do not require a key.
- **Model and embedding availability:** Gemini model/tool-call behaviour and local multilingual model quality require verification against current SDK/model versions and curated English/Hindi cases. Do not claim language parity in advance.
- **Infrastructure availability:** Docker Desktop/Engine and first-time model download/network access may be needed for later phases. No such runtime checks were possible in this audit.
- **Demo identity:** the README calls for a seeded demo identity/token; authentication must be server-validated and client IDs cannot prove ownership. The implementation should be labelled demo-grade, not production-grade.
- **Repository ignore rule:** `.gitignore` ignores the local prompt pack. Preserve this user-provided file and avoid changing that ignore behaviour unless a later explicit repository requirement calls for it.
- **No real data:** all fixtures, identities, orders, reservations, and handoff examples remain synthetic.

## Phase 0 evidence and completion

Inspected the full available tree, Git status/history, tracked files, ignore rules, README headings, and searched for package/config/container/CI/source/test/docs paths. Only `.gitignore`, `README.md`, and the locally ignored phase prompt pack existed before this phase. No application commands or tests were run because there is no application or tooling configuration yet.

Phase 0 changes are documentation only: architecture, plan, and ADR records. The next authorized task should be **Phase 1 — Project scaffold, configuration, logging, and local infrastructure**.
