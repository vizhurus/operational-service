.PHONY: install up down migrate makemigration test lint format pre-commit help

# ── Переменные ─────────────────────────────────────────────────────────────
COMPOSE     = docker compose
ALEMBIC     = $(COMPOSE) exec -T operational-service alembic
PYTEST      = $(COMPOSE) exec -T operational-service uv run pytest
RUFF        = uv run ruff

# Ждём пока Postgres станет ready
define WAIT_PG
	@echo "⏳ Waiting for postgres..."
	@until $(COMPOSE) exec -T postgres pg_isready -U op_user -q; do sleep 1; done
	@echo "✅ Postgres is ready"
endef

# ── Зависимости ────────────────────────────────────────────────────────────
install: ## Установить зависимости через uv (включая dev)
	uv sync --group dev
	uv run pre-commit install
	@echo "✅ Dependencies installed, pre-commit hooks set up"

# ── Сервис ─────────────────────────────────────────────────────────────────
up: ## Поднять все сервисы (postgres + redpanda + operational-service)
	$(COMPOSE) up --build

down: ## Остановить и удалить контейнеры + volumes
	$(COMPOSE) down -v

# ── Миграции ───────────────────────────────────────────────────────────────
migrate: ## Поднять postgres, накатить миграции, остановить postgres
	$(COMPOSE) up -d postgres operational-service
	$(WAIT_PG)
	$(ALEMBIC) upgrade head
	$(COMPOSE) stop postgres
	@echo "✅ Migrations applied"

makemigration: ## Поднять postgres, создать миграцию (msg="..."), остановить postgres
	@test -n "$(msg)" || (echo "❌ Usage: make makemigration msg='your message'" && exit 1)
	$(COMPOSE) up -d postgres operational-service
	$(WAIT_PG)
	$(ALEMBIC) revision --autogenerate -m "$(msg)"
	$(COMPOSE) stop postgres
	@echo "✅ Migration created"

# ── Тесты ──────────────────────────────────────────────────────────────────
test: ## Поднять postgres, запустить тесты, остановить postgres
	$(COMPOSE) up -d postgres operational-service
	$(WAIT_PG)
	$(ALEMBIC) upgrade head
	$(PYTEST) tests/ -v --tb=short
	$(COMPOSE) stop postgres

test-cov: ## Тесты с отчётом покрытия
	$(COMPOSE) up -d postgres operational-service
	$(WAIT_PG)
	$(ALEMBIC) upgrade head
	$(PYTEST) tests/ -v --tb=short --cov=app --cov-report=term-missing
	$(COMPOSE) stop postgres

# ── Линтинг / форматирование ──────────────────────────────────────────────
lint: ## Проверить код через ruff
	$(RUFF) check .

format: ## Отформатировать код через ruff
	$(RUFF) format .
	$(RUFF) check --fix .

pre-commit: ## Запустить pre-commit на всех файлах
	uv run pre-commit run --all-files

# ── Помощь ─────────────────────────────────────────────────────────────────
help: ## Показать все команды
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

db-show:
	$(COMPOSE) exec postgres psql -U op_user -d operational_db -c "SELECT * FROM stations;"
	$(COMPOSE) exec postgres psql -U op_user -d operational_db -c "SELECT * FROM rolling_stock;"
	$(COMPOSE) exec postgres psql -U op_user -d operational_db -c "SELECT * FROM trips;"
	$(COMPOSE) exec postgres psql -U op_user -d operational_db -c "SELECT * FROM events;"
