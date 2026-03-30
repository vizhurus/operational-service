import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import RollingStock


@pytest.mark.asyncio
async def test_create_wagon_returns_201(
    client: AsyncClient,
    mock_kafka_publish,
):
    response = await client.post(
        "/api/v1/rolling-stock",
        json={"type": "wagon", "inventory_number": "VG-00001"},
    )

    assert response.status_code == 201
    mock_kafka_publish.assert_called_once()


@pytest.mark.asyncio
async def test_create_wagon_response_body(
    client: AsyncClient,
    mock_kafka_publish,
):
    response = await client.post(
        "/api/v1/rolling-stock",
        json={"type": "wagon", "inventory_number": "VG-00001"},
    )

    data = response.json()

    assert data["type"] == "wagon"
    assert data["inventory_number"] == "VG-00001"
    assert data["status"] == "active"
    assert isinstance(data["id"], int)

    mock_kafka_publish.assert_called_once()


@pytest.mark.asyncio
async def test_create_rolling_stock_saves_to_db(
    client: AsyncClient,
    db_session: AsyncSession,
    mock_kafka_publish,
):
    response = await client.post(
        "/api/v1/rolling-stock",
        json={"type": "locomotive", "inventory_number": "LK-99999"},
    )

    rs_id = response.json()["id"]

    result = await db_session.execute(select(RollingStock).where(RollingStock.id == rs_id))
    rs = result.scalar_one_or_none()

    assert rs is not None
    assert rs.type.value == "locomotive"
    assert rs.inventory_number == "LK-99999"
    assert rs.status.value == "active"

    mock_kafka_publish.assert_called_once()


@pytest.mark.asyncio
async def test_create_rolling_stock_with_explicit_status(
    client: AsyncClient,
    mock_kafka_publish,
):
    response = await client.post(
        "/api/v1/rolling-stock",
        json={
            "type": "wagon",
            "inventory_number": "VG-00002",
            "status": "maintenance",
        },
    )

    assert response.status_code == 201
    assert response.json()["status"] == "maintenance"

    mock_kafka_publish.assert_called_once()


@pytest.mark.asyncio
async def test_create_rolling_stock_duplicate_inventory_returns_409(
    client: AsyncClient,
):
    payload = {"type": "wagon", "inventory_number": "VG-00001"}

    await client.post("/api/v1/rolling-stock", json=payload)
    response = await client.post("/api/v1/rolling-stock", json=payload)

    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


@pytest.mark.asyncio
async def test_create_rolling_stock_invalid_type_returns_422(
    client: AsyncClient,
):
    response = await client.post(
        "/api/v1/rolling-stock",
        json={"type": "submarine", "inventory_number": "XX-00001"},
    )

    assert response.status_code == 422
