# Operational Service

Сервис оперативной регистрации событий движения подвижного состава.

## Стек

| Слой | Инструмент |
|------|-----------|
| API | FastAPI |
| Kafka | FastStream |
| ORM | SQLAlchemy (async) |
| БД | PostgreSQL + Alembic |
| Тесты | pytest + pytest-asyncio |
| Линтинг | ruff |
| Пакеты | uv |

## Быстрый старт

```bash
# 1. Клонируем
git clone <repo> && cd operational-service

# 2. Устанавливаем зависимости (uv создаст .venv автоматически)
make install

# 3. Копируем .env
cp .env.example .env

# 4. Накатываем миграции (поднимает postgres, создаёт таблицы, останавливает)
make migrate

# 5. Поднимаем всё
make up
```

Swagger UI: http://localhost:8000/docs
Redpanda Console: http://localhost:8080

## Makefile команды

```
make install        # установить зависимости + pre-commit hooks
make up             # поднять все сервисы
make down           # остановить и удалить volumes
make migrate        # накатить миграции
make makemigration msg="add column"  # создать новую миграцию
make test           # запустить тесты
make lint           # проверить код (ruff)
make format         # отформатировать код (ruff)
make pre-commit     # запустить pre-commit на всех файлах
```

## Разработка

```bash
# Установка
uv sync --group dev

# pre-commit хуки (запускаются автоматически при git commit)
uv run pre-commit install

# Тесты
make test

# Линтинг
make lint

# Форматирование
make format
```

## Архитектура

```
POST /api/v1/events/arrival
          │
          ▼
    events.py (router)       ← Pydantic валидация
          │
          ▼
    event_service.py         ← бизнес-логика
          │
    ┌─────┴──────┐
    ▼            ▼
 PostgreSQL    Kafka (FastStream)
 (Event запись)  (rolling_stock_events / idle_events)
```

### Топики Kafka

| Топик | События |
|-------|---------|
| `rolling_stock_events` | ARRIVAL, DEPARTURE |
| `idle_events` | IDLE_START, IDLE_END |

Ключ сообщения = `rolling_stock_id` → порядок событий одного вагона гарантирован.

## API

```
POST /api/v1/stations           Создать станцию
POST /api/v1/rolling-stock      Создать подвижной состав
POST /api/v1/trips              Создать рейс
POST /api/v1/events/arrival     Прибытие на станцию
POST /api/v1/events/departure   Отправление со станции
POST /api/v1/events/idle/start  Начало простоя
POST /api/v1/events/idle/end    Конец простоя
GET  /health                    Health check
```

## Примеры запросов

```bash
# Создать станцию
curl -X POST http://localhost:8000/api/v1/stations \
  -H "Content-Type: application/json" \
  -d '{"code": "2000001", "name": "Москва-Товарная", "region": "Московский"}'

# Создать вагон
curl -X POST http://localhost:8000/api/v1/rolling-stock \
  -H "Content-Type: application/json" \
  -d '{"type": "wagon", "inventory_number": "VG-00001"}'

# Создать рейс
curl -X POST http://localhost:8000/api/v1/trips \
  -H "Content-Type: application/json" \
  -d '{
    "rolling_stock_id": 1, "from_station_id": 1, "to_station_id": 2,
    "planned_departure": "2026-02-01T08:00:00+00:00",
    "planned_arrival": "2026-02-01T18:00:00+00:00"
  }'

# Зафиксировать прибытие
curl -X POST http://localhost:8000/api/v1/events/arrival \
  -H "Content-Type: application/json" \
  -d '{"trip_id": 1, "station_id": 2, "rolling_stock_id": 1, "timestamp": "2026-02-01T18:30:00+00:00"}'
```
