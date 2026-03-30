import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Trip


async def _create_station(client: AsyncClient, code: str) -> str:
    r = await client.post("/api/v1/stations", json={"code": code, "name": f"Station {code}"})
    return r.json()["code"]


async def _create_rs(client: AsyncClient, inv: str) -> str:
    r = await client.post("/api/v1/rolling-stock", json={"type": "wagon", "inventory_number": inv})
    return r.json()["inventory_number"]


@pytest.mark.asyncio
async def test_create_trip_returns_201(client: AsyncClient):
    from_code = await _create_station(client, "ST-001")
    to_code = await _create_station(client, "ST-002")
    inv_num = await _create_rs(client, "VG-001")

    response = await client.post(
        "/api/v1/trips",
        json={
            "rolling_stock_inventory_number": inv_num,
            "from_station_code": from_code,
            "to_station_code": to_code,
            "planned_departure": "2026-02-01T08:00:00+00:00",
            "planned_arrival": "2026-02-01T18:00:00+00:00",
        },
    )
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_create_trip_response_body(client: AsyncClient):
    from_code = await _create_station(client, "ST-001")
    to_code = await _create_station(client, "ST-002")
    inv_num = await _create_rs(client, "VG-001")

    response = await client.post(
        "/api/v1/trips",
        json={
            "rolling_stock_inventory_number": inv_num,
            "from_station_code": from_code,
            "to_station_code": to_code,
            "planned_departure": "2026-02-01T08:00:00+00:00",
            "planned_arrival": "2026-02-01T18:00:00+00:00",
        },
    )
    data = response.json()
    assert data["rolling_stock_inventory_number"] == inv_num
    assert data["from_station_code"] == from_code
    assert data["to_station_code"] == to_code
    assert isinstance(data["id"], int)


@pytest.mark.asyncio
async def test_create_trip_saves_to_db(client: AsyncClient, db_session: AsyncSession):
    from_code = await _create_station(client, "ST-001")
    to_code = await _create_station(client, "ST-002")
    inv_num = await _create_rs(client, "VG-001")

    response = await client.post(
        "/api/v1/trips",
        json={
            "rolling_stock_inventory_number": inv_num,
            "from_station_code": from_code,
            "to_station_code": to_code,
            "planned_departure": "2026-02-01T08:00:00+00:00",
            "planned_arrival": "2026-02-01T18:00:00+00:00",
        },
    )
    trip_id = response.json()["id"]

    result = await db_session.execute(select(Trip).where(Trip.id == trip_id))
    trip = result.scalar_one_or_none()
    assert trip is not None
    assert trip.rolling_stock_inventory_number == inv_num


@pytest.mark.asyncio
async def test_create_trip_arrival_before_departure_returns_422(client: AsyncClient):
    from_code = await _create_station(client, "ST-001")
    to_code = await _create_station(client, "ST-002")
    inv_num = await _create_rs(client, "VG-001")

    response = await client.post(
        "/api/v1/trips",
        json={
            "rolling_stock_inventory_number": inv_num,
            "from_station_code": from_code,
            "to_station_code": to_code,
            "planned_departure": "2026-02-01T18:00:00+00:00",
            "planned_arrival": "2026-02-01T08:00:00+00:00",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_trip_equal_times_returns_422(client: AsyncClient):
    from_code = await _create_station(client, "ST-001")
    to_code = await _create_station(client, "ST-002")
    inv_num = await _create_rs(client, "VG-001")

    response = await client.post(
        "/api/v1/trips",
        json={
            "rolling_stock_inventory_number": inv_num,
            "from_station_code": from_code,
            "to_station_code": to_code,
            "planned_departure": "2026-02-01T08:00:00+00:00",
            "planned_arrival": "2026-02-01T08:00:00+00:00",
        },
    )
    assert response.status_code == 422
