.PHONY: setup dev up down logs fmt lint test migrate upgrade clean

setup:
	python3 -m venv venv || true
	. venv/bin/activate && pip install --upgrade pip pre-commit
	pre-commit install

dev: up logs

up:
	docker compose up -d --build

down:
	docker compose down -v

logs:
	docker compose logs -f --tail=100

fmt:
	docker compose exec -T api ruff check --fix api/ || true
	docker compose exec -T api black api/ || true
	docker compose exec -T worker ruff check --fix worker/ || true
	docker compose exec -T worker black worker/ || true
	docker compose exec -T scheduler ruff check --fix scheduler/ || true
	docker compose exec -T scheduler black scheduler/ || true

lint:
	docker compose exec -T api ruff check api/
	docker compose exec -T api mypy api/
	docker compose exec -T worker ruff check worker/
	docker compose exec -T worker mypy worker/
	docker compose exec -T scheduler ruff check scheduler/
	docker compose exec -T scheduler mypy scheduler/

test:
	docker compose exec -T api pytest -q || true
	docker compose exec -T worker pytest -q || true

migrate:
	docker compose exec api alembic -c infra/alembic.ini revision --autogenerate -m "auto"

upgrade:
	docker compose exec api alembic -c infra/alembic.ini upgrade head

clean:
	docker compose down -v
	find . -type d -name __pycache__ -exec rm -r {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete || true
	find . -type f -name "*.pyo" -delete || true
	find . -type d -name "*.egg-info" -exec rm -r {} + 2>/dev/null || true

