# Phase 8 — Containers, CI, deployment documentation

## Delivered

- Converted API and UI Dockerfiles to deterministic locked multi-stage builds with slim Python runtime stages, non-root application users, and runtime-only copied files.
- API binds `0.0.0.0` and honors `PORT`; Streamlit container does the same. Compose sets local service ports, loopback-only published API/UI ports, service health checks, restart policies, private backend network, and persistent PostgreSQL volume with no host DB port.
- Streamlit reads API URL, demo token, and synthetic session ID from Streamlit secrets, with environment fallback for local Compose. No secret is copied into an image.
- Added explicit one-time migration/seed/ingest targets. App startup and restart do not mutate or reingest data.
- CI includes Ruff, import contracts, scoped typing, security tests, architecture tests, complete unit/integration suite using PostgreSQL + pgvector, evaluation, Compose config validation, and API/UI Docker builds.
- Added a deployment smoke script for liveness/readiness, cited chat, owned order status, rejected and confirmed proposals, and handoff. It uses only synthetic credentials and discloses its synthetic writes.
- Added local setup, hosted split deployment, environment/secret setup, pooling, CORS, limits, provider spend, rollback, teardown, and failure guidance.

## Architecture evidence

The deployed unit remains the layered modular monolith in the API image; UI remains an HTTP client container. Database access stays on the Compose backend network and is not published. Hosted instructions use managed private PostgreSQL/pgvector, one HTTPS FastAPI edge, and Streamlit Community Cloud. Migration is an explicit release operation, separate from replica startup. Health/readiness, provider timeout, request body limit, in-process rate limit, action expiry, structured redacted logs, and connection pool limits are documented.

Dependency direction/import contracts passed locally in Phase VIII validation (see checks below); no service split or domain dependency was introduced.

## Verification status

- `docker compose config --quiet`: passed.
- `docker compose build`: passed for API and UI images. The API image completed with the locked Linux runtime and its Alembic command ran successfully; the previous stale image's `exec format error` did not reproduce after a clean multi-stage build.
- Isolated clean Compose project (`-p phase8verify`) created a fresh volume, started pgvector/PostgreSQL, applied both Alembic migrations, seeded 2 customers/14 menu items/6 orders/6 reservations, ingested 7 documents/22 chunks, then started API/UI. All three containers reported healthy; ports were loopback-only for API/UI and private for DB.
- Local deployment smoke with `--skip-provider-chat`: liveness, readiness, owned order status, rejected proposal, confirmed proposal, and handoff passed. Live model chat/citation was skipped because no provider key is configured; this is not evidence for model chat. The smoke created a synthetic confirmed reservation and handoff in the isolated verification volume; the isolated project is removed after recording verification.
- Full test suite against PostgreSQL/pgvector: **87 passed**, one Starlette deprecation warning. Ruff, format, lock, import contracts, and scoped mypy passed. Compose config validation passed. Secret scan of API/UI container logs found neither the configured demo token nor database password.
- Hosted deployment: **not deployed**. No hosted credentials or URLs were provided, and no public core journeys were run.
- Latest recorded GitHub Actions run [51393484853](https://github.com/Prishu-04/Restaurant-AI-Agent-with-RAG-and-Tool-Callin/actions/runs/51393484853) completed successfully on commit `b0c3caba8a1e12ff346b81f3fa8e0ee02298c3e1`. It completed migrations, seed/ingest repeatability, Alembic check, Ruff lint/format, import contracts, scoped mypy, security tests, architecture tests, full pytest, evaluation, API/UI Docker builds, and Compose config validation. Phase 9's final local verification details, including its later Docker storage failure, are in `docs/phase-9-report.md`.

## Remaining risks

- The deployment smoke includes a provider-backed policy chat, which can incur provider cost. The confirmed-proposal smoke creates a synthetic reservation; cleanup is documented and the reservation code is printed.
- Rate limiting is in-process, so multiple API replicas have separate counters.
- Host database connection capacity must account for up to 10 pooled connections per API process/replica plus release jobs.
- Managed provider-specific TLS, network allow-list, secret, backup, and deployment settings require verification in the target account.
- No hosted deployment success is claimed until live health and core journeys pass.
