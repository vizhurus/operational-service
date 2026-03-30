import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Station


@pytest.mark.asyncio
async def test_create_station_returns_201(client: AsyncClient):
    response = await client.post(
        "/api/v1/stations",
        json={"code": "2000001", "name": "Москва-Товарная", "region": "Московский"},
    )
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_create_station_response_body(client: AsyncClient):
    response = await client.post(
        "/api/v1/stations",
        json={"code": "2000001", "name": "Москва-Товарная", "region": "Московский"},
    )
    data = response.json()
    assert data["code"] == "2000001"
    assert data["name"] == "Москва-Товарная"
    assert data["region"] == "Московский"
    assert isinstance(data["id"], int)


@pytest.mark.asyncio
async def test_create_station_saves_to_db(client: AsyncClient, db_session: AsyncSession):
    response = await client.post(
        "/api/v1/stations",
        json={"code": "2000001", "name": "Москва-Товарная", "region": "Московский"},
    )
    station_id = response.json()["id"]

    result = await db_session.execute(select(Station).where(Station.id == station_id))
    station = result.scalar_one_or_none()

    assert station is not None
    assert station.code == "2000001"
    assert station.name == "Москва-Товарная"
    assert station.region == "Московский"


@pytest.mark.asyncio
async def test_create_station_without_region(client: AsyncClient, db_session: AsyncSession):
    response = await client.post(
        "/api/v1/stations",
        json={"code": "2000002", "name": "Питер-Товарный"},
    )
    assert response.status_code == 201
    assert response.json()["region"] is None

    result = await db_session.execute(select(Station).where(Station.code == "2000002"))
    assert result.scalar_one_or_none() is not None


@pytest.mark.asyncio
async def test_create_station_duplicate_code_returns_409(client: AsyncClient):
    payload = {"code": "2000001", "name": "Станция 1"}
    await client.post("/api/v1/stations", json=payload)
    response = await client.post("/api/v1/stations", json=payload)
    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


@pytest.mark.asyncio
async def test_create_station_missing_name_returns_422(client: AsyncClient):
    response = await client.post("/api/v1/stations", json={"code": "2000001"})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_station_empty_code_returns_422(client: AsyncClient):
    response = await client.post(
        "/api/v1/stations",
        json={"code": "", "name": "Без кода"},
    )
    assert response.status_code == 422
