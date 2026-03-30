FROM python:3.11-slim

# Устанавливаем uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# Зависимости (кешируется если pyproject.toml не менялся)
COPY pyproject.toml .
RUN uv sync --no-dev --no-install-project

# Исходный код
COPY . .
RUN uv sync --no-dev

ENV PATH="/app/.venv/bin:$PATH"

CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
