"""Test fixtures: an in-memory database, a signed-in client, and a frozen today.

The suite runs on SQLite via aiosqlite so `pytest` needs nothing running. The
models are dialect-aware (see app/models/types.py) precisely so this works;
anything that would only behave correctly on Postgres does not belong in a unit
test anyway.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from datetime import date

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.api.deps import get_session, today
from app.main import create_app
from app.models.base import Base

# Every date in the fixtures is anchored here.
TODAY = date(2026, 9, 10)

TEST_PHONE = "01712345678"
TEST_PASSWORD = "khamar123"


@pytest.fixture
def frozen_today() -> date:
    return TODAY


@pytest_asyncio.fixture
async def engine():
    eng = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture
async def session_factory(engine):
    return async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


@pytest_asyncio.fixture
async def session(session_factory) -> AsyncGenerator[AsyncSession, None]:
    async with session_factory() as s:
        yield s


@pytest_asyncio.fixture
async def app(session_factory):
    application = create_app()

    async def override_session() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as s:
            try:
                yield s
                await s.commit()
            except Exception:
                await s.rollback()
                raise

    application.dependency_overrides[get_session] = override_session
    application.dependency_overrides[today] = lambda: TODAY
    return application


@pytest_asyncio.fixture
async def client(app) -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test/api/v1") as c:
        yield c


@pytest_asyncio.fixture
async def registered(client: AsyncClient) -> dict:
    res = await client.post(
        "/auth/register",
        json={
            "phone": TEST_PHONE,
            "password": TEST_PASSWORD,
            "name": "Rahima Khatun",
            "farm_name": "Trishal Khamar",
            "district": "Mymensingh",
            "upazila": "Trishal",
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


@pytest_asyncio.fixture
async def auth(app, registered: dict) -> AsyncGenerator[AsyncClient, None]:
    """A *separate* client carrying the bearer token.

    Deliberately not the `client` fixture: the public tests have to be able to
    prove they are anonymous, and a test that signs in as a second farmer must
    not change who the first one is.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test/api/v1",
        headers={"Authorization": f"Bearer {registered['access_token']}"},
    ) as c:
        yield c


@pytest_asyncio.fixture
async def feed_items(auth: AsyncClient) -> dict[str, str]:
    """Name -> id, from the catalogue seeded at registration."""
    res = await auth.get("/feed-items")
    assert res.status_code == 200, res.text
    return {item["name_en"]: item["id"] for item in res.json()}


@pytest_asyncio.fixture
async def cow(auth: AsyncClient) -> dict:
    """Lalu: a Sahiwal bull being fattened, as in the prototype."""
    res = await auth.post(
        "/animals",
        json={
            "name": "Lalu",
            "species": "cow",
            "sex": "male",
            "breed": "Sahiwal",
            "date_of_birth": "2024-11-02",
            "purchase_date": "2026-03-01",
            "purchase_price": "96000",
        },
    )
    assert res.status_code == 201, res.text
    return res.json()
