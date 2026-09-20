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
from app.core.constants import BREED_SEED, PLAN_SEED, SPECIES_SEED
from app.main import create_app
from app.models.base import Base
from app.models.breed import Breed
from app.models.plan import Plan
from app.models.species import Species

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
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    # The species/plans catalogues are seeded by the Alembic migration in
    # production; the test suite bypasses Alembic (see module docstring), so
    # seed them here instead — every animal-creation test resolves a species
    # code against this table.
    async with factory() as s:
        species_by_code: dict[str, Species] = {}
        for seed in SPECIES_SEED:
            row = Species(
                code=seed.code,
                name_en=seed.name_en,
                name_bn=seed.name_bn,
                animal_group=seed.animal_group,
                tag_prefix=seed.tag_prefix,
                production_kind=seed.production_kind,
                gestation_days=seed.gestation_days,
                normal_gain_low=seed.normal_gain_low,
                normal_gain_high=seed.normal_gain_high,
                typical_unit=seed.typical_unit,
                icon=seed.icon,
                sort_order=seed.sort_order,
            )
            s.add(row)
            species_by_code[seed.code] = row
        await s.flush()
        for breed in BREED_SEED:
            s.add(
                Breed(
                    species_id=species_by_code[breed.species_code].id,
                    name_en=breed.name_en,
                    name_bn=breed.name_bn,
                )
            )
        for plan in PLAN_SEED:
            s.add(
                Plan(
                    code=plan.code,
                    name=plan.name,
                    max_members=plan.max_members,
                    max_animals=plan.max_animals,
                    price_bdt=plan.price_bdt,
                    features=plan.features,
                )
            )
        await s.commit()
    return factory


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
