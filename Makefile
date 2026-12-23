.PHONY: up down logs migrate seed test lint smoke evaluate

up:
	docker compose up --build -d

down:
	docker compose down

logs:
	docker compose logs -f --tail=100

migrate:
	docker compose exec api alembic upgrade head

seed:
	docker compose exec api python -m app.adapters.inbound.cli.commands seed

test:
	uv run pytest -q

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run lint-imports
	uv run mypy --follow-imports=skip --ignore-missing-imports app/core/logging.py app/adapters/inbound/http/middleware.py app/application/agent/orchestrator.py app/application/use_cases/retrieve_knowledge.py scripts/evaluate_phase7.py scripts/evaluation_metrics.py

smoke:
	uv run python scripts/smoke_test.py

evaluate:
	uv run python scripts/evaluate_phase7.py
