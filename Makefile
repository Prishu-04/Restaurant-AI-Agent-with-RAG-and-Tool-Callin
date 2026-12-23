.PHONY: up down logs test lint smoke

up:
	docker compose up --build -d

down:
	docker compose down

logs:
	docker compose logs -f --tail=100

test:
	uv run pytest -q

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run lint-imports

smoke:
	uv run python scripts/smoke_test.py
