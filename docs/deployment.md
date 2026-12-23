# Local and hosted deployment

## Topology and trust boundaries

The application is one modular monolith in two containers: FastAPI owns application orchestration, and Streamlit is an HTTP client. PostgreSQL with pgvector is private on the Compose backend network and has no published port. Local API/UI ports bind to loopback only. A hosted split uses the same API image on Render, managed PostgreSQL with pgvector, and Streamlit Community Cloud as the UI. Only HTTPS UI/API endpoints are public; do not expose database ports.

## Local Compose setup

Requirements: Docker Desktop with Linux containers, at least 8 GB free disk space for the first CPU embedding/model image build, and a provider key only if live LLM chat is needed.

1. Copy `.env.example` to `.env` and set `POSTGRES_PASSWORD`, `DATABASE_URL`, and a random `DEMO_API_TOKEN` (at least 32 characters). Keep `.env` local. For a URL-safe password, generate one with `python -c "import secrets; print(secrets.token_urlsafe(32))"`; set `DATABASE_URL=postgresql+asyncpg://app:<same-password>@db:5432/restaurant_ai`. If the password contains URL-reserved characters, percent-encode it in the URL.
2. Set `GEMINI_API_KEY` in `.env` when `LLM_PROVIDER=gemini`; otherwise configure the Ollama URL/model and make its endpoint reachable from Docker. Use provider dashboard spend limits before enabling a paid provider.
3. Build once, start PostgreSQL, and initialize a new persistent database explicitly:

   ```sh
   docker compose build
   docker compose up -d db
   docker compose run --rm api alembic upgrade head
   docker compose run --rm api python -m app.adapters.inbound.cli.commands seed
   docker compose run --rm api python -m app.adapters.inbound.cli.commands ingest --path data/knowledge
   docker compose up -d api ui
   ```

   The initialization commands are repeatable. They are not part of container startup and are not rerun on restart. For a later corpus update, run the explicit ingest command again after reviewing the corpus.

4. Open the UI at `http://localhost:8501`. API is `http://localhost:8000`; liveness is `/health/live`, database readiness is `/health/ready`. Compose probes readiness and Streamlit health. The database is not available on the host network.
5. Check `docker compose ps`, `docker compose logs --tail=100 api ui db`, or follow logs with `docker compose logs -f --tail=100`. `make up`, `make down`, and `make logs` are shortcuts. `make init-data` builds the API image, starts DB, and applies migration/seed/ingest once; then run `make up`.

Local ports can be changed with `API_HOST_PORT` and `UI_HOST_PORT`. Compose binds them to `127.0.0.1`. For a different local origin, update `CORS_ORIGINS` to a JSON array such as `["http://localhost:8502"]`.

### Clean reset and rollback

Normal shutdown is `docker compose down`; it retains `postgres_data`. Restart with `docker compose up -d`. To remove all local database records, reservations, reports stored in DB, and vectors, use `docker compose down -v`, then repeat the migration, seed, and ingest commands. This is destructive. For a code rollback, redeploy the prior image tag and run only migrations that are backward-compatible with that version. Schema downgrade is not automated; take a managed DB backup before a production migration and use an explicit reviewed Alembic downgrade only when supported.

Common failures:

- `dockerDesktopLinuxEngine` pipe missing: start Docker Desktop and confirm `docker version` has a Server section.
- `no space left`, `/dev/sdd` I/O, or read-only filesystem: free host disk space and inspect Docker Desktop WSL data-disk health before retrying; do not reset the data disk without backup.
- API readiness is 503 on a fresh volume: migrations have not been applied, or DB credentials/URL do not match. Run migration once and inspect `docker compose logs db api`.
- API container exits on provider setup: validate provider selection/key/endpoint. Provider calls have an application timeout; never put keys in command-line arguments or logs.
- UI says API unavailable: check API health, internal `API_BASE_URL`, and CORS origin. Compose UI calls `http://api:8000` inside the private network.
- Image build is slow: the API image includes CPU-only embedding dependencies. Keep enough disk for the image and model cache; do not mount the Windows `.venv` into a Linux container.

## Optional hosted split

No public deployment is configured by this repository. Create the resources in provider dashboards and store credentials only in their secret managers.

### Managed PostgreSQL + pgvector

Create PostgreSQL 16 with the `vector` extension enabled. Restrict ingress to the API service, require TLS for external connections, use a dedicated least-privilege application role, and take a backup before migrations. Supply the API a SQLAlchemy async URL (`postgresql+asyncpg://...`) using the provider's private connection endpoint when available. Current pool configuration is 5 base connections plus up to 5 overflow per API process; budget up to 10 connections per process/replica plus migration jobs against provider limits. The DB must remain private.

### API container service (for example Render)

Create a Docker web service from `Dockerfile.api`. The image binds `0.0.0.0` and honors the platform-provided `PORT` (default 8000 locally). Set secrets/config in the host service dashboard:

| Variable | Value |
|---|---|
| `APP_ENV` | `production` |
| `DATABASE_URL` | Secret managed PostgreSQL async URL |
| `DEMO_API_TOKEN` | Secret random token, 32+ characters |
| `DEMO_SESSION_ID` | Synthetic seeded session ID, normally `50000000-0000-4000-8000-000000000001` |
| `LLM_PROVIDER` | `gemini` or `ollama` |
| `GEMINI_API_KEY` | Secret, only for Gemini |
| `GEMINI_MODEL` | Approved model identifier |
| `CORS_ORIGINS` | JSON array containing the exact HTTPS Streamlit origin |
| `RATE_LIMIT_PER_MINUTE` | Start at 30 and tune from observed traffic/provider limits |
| `ACTION_TTL_MINUTES` | Keep short; default 10 minutes |
| `AGENT_TIMEOUT_SECONDS` | Default 20 seconds; keep below the platform request timeout |
| `MAX_REQUEST_BYTES` | Default 16384; retain a bounded request limit |

Set provider spend/quota limits in the provider account. Require HTTPS at the platform edge, use the service's HTTPS URL, and set a health check to `/health/ready`; use `/health/live` for liveness. Logs are structured and should be access-restricted with short retention. Do not enable request-body logging. Never place API keys in build args or image layers.

Run migrations as a controlled release step before routing traffic to a new version, using a one-off job from the same image with command `alembic upgrade head`. Run seed and ingest only for initial synthetic demo setup or an intentional corpus release:

```sh
python -m app.adapters.inbound.cli.commands seed
python -m app.adapters.inbound.cli.commands ingest --path data/knowledge
```

Use the provider's one-off job/console and inject the same managed database secret. Do not run these from every replica at startup. Verify readiness after migration and before promoting the new API image.

### Streamlit Community Cloud

Deploy `ui/streamlit_app.py` from the repository. Add these values in Streamlit's app Secrets (not source control):

```toml
API_BASE_URL = "https://your-api-host.example"
DEMO_API_TOKEN = "<stored-in-secret-manager>"
DEMO_SESSION_ID = "50000000-0000-4000-8000-000000000001"
```

Set API `CORS_ORIGINS` to the exact `https://<your-app>.streamlit.app` origin, without a path or wildcard. Verify HTTPS works from the UI host to API and from API to the managed DB. The shared demo token/session is synthetic public-demo access, not individual user authentication.

## Environment and operational limits

`.env.example` lists local settings. API configuration includes the database URL, timezone, provider/model, embedding model/dimension, retrieval top K/score, agent turn/context/time limits, request byte cap, rate limit, action TTL, CORS allow-list, and demo credentials. SQLAlchemy pooling is 5 + 5 overflow per process with pre-ping and a 2-second connect timeout. Rate limiting is in-process and is not a distributed quota; multiple replicas multiply the effective limit. Provider timeout defaults to 20 seconds and a confirmation request is separately server-gated with expiring actions.

This deployment is a synthetic demo only. Do not submit real customer, payment, authentication, or sensitive allergy data. Use HTTPS publicly, rotate demo/provider secrets through host secret managers, configure spend limits, and monitor provider/database failures and readiness. No uptime, security certification, or production readiness is claimed.

## Deployment smoke checks

After migration, synthetic seed/ingest, and configuration, run from a trusted operator shell with secret-manager values injected as environment variables (do not put them on the command line):

```sh
API_BASE_URL=https://your-api-host.example \
DEMO_API_TOKEN="$DEMO_API_TOKEN" \
DEMO_SESSION_ID=50000000-0000-4000-8000-000000000001 \
python scripts/deployment_smoke.py
```

PowerShell equivalent: set `$env:API_BASE_URL`, `$env:DEMO_API_TOKEN`, and `$env:DEMO_SESSION_ID`, then run `python scripts/deployment_smoke.py`. The script checks liveness/readiness, a cited policy chat, owned order status, proposal rejection, proposal confirmation, and handoff. It makes a live policy chat request (and may incur provider cost), creates one synthetic confirmed reservation and one handoff ticket, and prints the synthetic reservation code for cleanup. Run it only against a synthetic demo deployment. Confirm the returned statuses and inspect the UI/API logs without enabling payload logging.

For a local environment without an LLM provider credential, add `--skip-provider-chat` to verify readiness, owner-scoped structured order status, rejection, confirmation, and handoff. That mode explicitly skips live chat/citation verification and must not be used as evidence that model chat works.

## Redeploy and teardown

Deploy immutable image/revision identifiers, run the reviewed migration job, verify readiness, then run the smoke script before declaring the release verified. If smoke fails, route traffic back to the previous image and preserve logs; do not remove the DB volume. Restore a backup only through the managed database provider's documented procedure.

To stop hosted spend, remove/scale down the Streamlit app and API service, then delete the managed database only after exporting any required synthetic evidence. Remove provider keys and revoke the demo token in the secret manager. Check all provider dashboards for retained disks, backups, snapshots, and build artifacts; service deletion may not remove these automatically. Do not leave paid databases or persistent disks running unintentionally.

## Verification status

Hosted deployment: **not deployed**. No hosted URLs or deployment credentials were available for this phase. Local Compose build and smoke evidence must be recorded in `docs/phase-8-report.md` after the environment-specific check; documentation alone is not deployment verification.
