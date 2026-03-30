import pytest
import pytest_asyncio
from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, patch

from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.session import Base, get_db
from app.main import app

SQLITE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture(scope="module")
async def sqlite_engine():
    engine = create_async_engine(SQLITE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture(scope="module")
def sqlite_session_factory(sqlite_engine):
    return async_sessionmaker(
        bind=sqlite_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


@pytest_asyncio.fixture
async def sqlite_client(sqlite_session_factory) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with sqlite_session_factory() as session:
            yield session

    with (
        patch("app.broker.kafka.broker.start", new_callable=AsyncMock),
        patch("app.broker.kafka.broker.close", new_callable=AsyncMock),
        patch("app.broker.kafka.broker.publish", new_callable=AsyncMock),
    ):
        app.dependency_overrides[get_db] = override_get_db
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as c:
            yield c
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_sqlite_create_station_returns_201(sqlite_client: AsyncClient):
    response = await sqlite_client.post(
        "/api/v1/stations",
        json={"code": "2000001", "name": "Москва-Товарная", "region": "Московский"},
    )
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_sqlite_create_station_response_body(sqlite_client: AsyncClient):
    response = await sqlite_client.post(
        "/api/v1/stations",
        json={"code": "2000002", "name": "Питер-Товарный", "region": "Северо-Западный"},
    )
    data = response.json()
    assert data["code"] == "2000002"
    assert data["name"] == "Питер-Товарный"
    assert data["region"] == "Северо-Западный"
    assert isinstance(data["id"], int)