from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Event


async def _create_station(client: AsyncClient, code: str) -> str:
    r = await client.post("/api/v1/stations", json={"code": code, "name": f"Station {code}"})
    return r.json()["code"]


async def _create_rs(client: AsyncClient, inv: str) -> str:
    r = await client.post("/api/v1/rolling-stock", json={"type": "wagon", "inventory_number": inv})
    return r.json()["inventory_number"]


async def _create_trip(
    client: AsyncClient, inv_num: str, from_code: str, to_code: str
) -> int:
    r = await client.post(
        "/api/v1/trips",
        json={
            "rolling_stock_inventory_number": inv_num,
            "from_station_code": from_code,
            "to_station_code": to_code,
            "planned_departure": "2026-02-01T08:00:00+00:00",
            "planned_arrival": "2026-02-01T18:00:00+00:00",
        },
    )
    return r.json()["id"]


@pytest_asyncio.fixture
async def base_entities(client: AsyncClient):
    st1 = await _create_station(client, "ST-001")
    st2 = await _create_station(client, "ST-002")
    inv_num = await _create_rs(client, "VG-001")
    trip = await _create_trip(client, inv_num, st1, st2)
    return {
        "station_code": st2,
        "rolling_stock_inventory_number": inv_num,
        "trip_id": trip,
    }


# ── Arrival ────────────────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_arrival_returns_201(client: AsyncClient, base_entities):
    response = await client.post(
        "/api/v1/events/arrival",
        json={**base_entities, "timestamp": "2026-02-01T18:30:00+00:00"},
    )
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_arrival_response_body(client: AsyncClient, base_entities):
    response = await client.post(
        "/api/v1/events/arrival",
        json={**base_entities, "timestamp": "2026-02-01T18:30:00+00:00"},
    )
    data = response.json()
    assert data["event_type"] == "ARRIVAL"
    assert data["rolling_stock_inventory_number"] == base_entities["rolling_stock_inventory_number"]
    assert "event_id" in data


@pytest.mark.asyncio
async def test_arrival_saves_to_db(client: AsyncClient, db_session: AsyncSession, base_entities):
    response = await client.post(
        "/api/v1/events/arrival",
        json={**base_entities, "timestamp": "2026-02-01T18:30:00+00:00"},
    )
    event_id = response.json()["event_id"]

    result = await db_session.execute(select(Event).where(Event.event_id == event_id))
    event = result.scalar_one_or_none()

    assert event is not None
    assert event.event_type.value == "ARRIVAL"
    assert event.rolling_stock_inventory_number == base_entities["rolling_stock_inventory_number"]


@pytest.mark.asyncio
async def test_arrival_publishes_to_kafka(
    client: AsyncClient, mock_kafka_publish: AsyncMock, base_entities
):
    mock_kafka_publish.reset_mock()

    await client.post(
        "/api/v1/events/arrival",
        json={**base_entities, "timestamp": "2026-02-01T18:30:00+00:00"},
    )
    mock_kafka_publish.assert_called_once()
    call_kwargs = mock_kafka_publish.call_args
    assert call_kwargs.kwargs.get("topic") == "rolling_stock_events"
    message = call_kwargs.args[0]
    assert message["event_type"] == "ARRIVAL"
    assert (
        message["rolling_stock_inventory_number"]
        == base_entities["rolling_stock_inventory_number"]
    )
    assert "event_id" in message
    assert "timestamp" in message


# ── Departure ──────────────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_departure_returns_201_and_saves_to_db(
    client: AsyncClient, db_session: AsyncSession, base_entities
):
    response = await client.post(
        "/api/v1/events/departure",
        json={**base_entities, "timestamp": "2026-02-01T08:15:00+00:00"},
    )
    assert response.status_code == 201

    event_id = response.json()["event_id"]
    result = await db_session.execute(select(Event).where(Event.event_id == event_id))
    event = result.scalar_one_or_none()
    assert event is not None
    assert event.event_type.value == "DEPARTURE"


@pytest.mark.asyncio
async def test_departure_publishes_to_events_topic(
    client: AsyncClient, mock_kafka_publish: AsyncMock, base_entities
):
    await client.post(
        "/api/v1/events/departure",
        json={**base_entities, "timestamp": "2026-02-01T08:15:00+00:00"},
    )
    call_kwargs = mock_kafka_publish.call_args
    assert call_kwargs.kwargs.get("topic") == "rolling_stock_events"


# ── Idle Start ─────────────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_idle_start_returns_201_and_saves_to_db(
    client: AsyncClient, db_session: AsyncSession, base_entities
):
    response = await client.post(
        "/api/v1/events/idle/start",
        json={**base_entities, "timestamp": "2026-02-01T19:00:00+00:00"},
    )
    assert response.status_code == 201

    event_id = response.json()["event_id"]
    result = await db_session.execute(select(Event).where(Event.event_id == event_id))
    event = result.scalar_one_or_none()
    assert event is not None
    assert event.event_type.value == "IDLE_START"


@pytest.mark.asyncio
async def test_idle_start_publishes_to_idle_topic(
    client: AsyncClient, mock_kafka_publish: AsyncMock, base_entities
):
    await client.post(
        "/api/v1/events/idle/start",
        json={**base_entities, "timestamp": "2026-02-01T19:00:00+00:00"},
    )
    call_kwargs = mock_kafka_publish.call_args
    assert call_kwargs.kwargs.get("topic") == "idle_events"


# ── Idle End ───────────────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_idle_end_returns_201_and_saves_to_db(
    client: AsyncClient, db_session: AsyncSession, base_entities
):
    response = await client.post(
        "/api/v1/events/idle/end",
        json={**base_entities, "timestamp": "2026-02-01T21:00:00+00:00"},
    )
    assert response.status_code == 201

    event_id = response.json()["event_id"]
    result = await db_session.execute(select(Event).where(Event.event_id == event_id))
    event = result.scalar_one_or_none()
    assert event is not None
    assert event.event_type.value == "IDLE_END"


@pytest.mark.asyncio
async def test_idle_end_publishes_to_idle_topic(
    client: AsyncClient, mock_kafka_publish: AsyncMock, base_entities
):
    await client.post(
        "/api/v1/events/idle/end",
        json={**base_entities, "timestamp": "2026-02-01T21:00:00+00:00"},
    )
    call_kwargs = mock_kafka_publish.call_args
    assert call_kwargs.kwargs.get("topic") == "idle_events"


# ── Kafka key ──────────────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_event_published_with_rolling_stock_key(
    client: AsyncClient, mock_kafka_publish: AsyncMock, base_entities
):
    await client.post(
        "/api/v1/events/arrival",
        json={**base_entities, "timestamp": "2026-02-01T18:30:00+00:00"},
    )
    call_kwargs = mock_kafka_publish.call_args
    key = call_kwargs.kwargs.get("key")
    expected_key = base_entities["rolling_stock_inventory_number"].encode()
    assert key == expected_key
