.PHONY: up down logs migrate seed ingest init-data test lint smoke deployment-smoke evaluate

up:
	docker compose up --build -d

down:
	docker compose down

logs:
	docker compose logs -f --tail=100

migrate:
	docker compose run --rm api alembic upgrade head

seed:
	docker compose run --rm api python -m app.adapters.inbound.cli.commands seed

ingest:
	docker compose run --rm api python -m app.adapters.inbound.cli.commands ingest --path data/knowledge

init-data:
	docker compose build api
	docker compose up -d db
	docker compose run --rm api alembic upgrade head
	docker compose run --rm api python -m app.adapters.inbound.cli.commands seed
	docker compose run --rm api python -m app.adapters.inbound.cli.commands ingest --path data/knowledge

test:
	uv run pytest -q

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run lint-imports
	uv run mypy --follow-imports=skip --ignore-missing-imports app/core/logging.py app/adapters/inbound/http/middleware.py app/application/agent/orchestrator.py app/application/use_cases/retrieve_knowledge.py scripts/evaluate_phase7.py scripts/evaluation_metrics.py

smoke:
	uv run python scripts/smoke_test.py

deployment-smoke:
	uv run python scripts/deployment_smoke.py

evaluate:
	uv run python scripts/evaluate_phase7.py
