"""The permission matrix — the real specification of phase 2 step 2.

For every mutating (or otherwise gated) farmer-facing endpoint, five actors
are tried against it:

- owner            — passes every permission implicitly
- staff_with       — a staff member holding exactly the permission this
                      endpoint requires
- staff_without    — a staff member holding none
- outsider         — an active member of a *different* farm, given this
                      farm's id via X-Farm-Id
- anonymous        — no bearer token at all

Expected results are the same shape for every case: owner and staff_with
succeed, staff_without gets 403 (wrong permission), outsider gets 404 (not a
member of this farm), anonymous gets 401 (not signed in).
"""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.constants import FarmRole, MemberStatus
from app.models.farm_member import FarmMember

TEST_PASSWORD = "khamar123"

SetupResult = tuple[str, str, dict]  # (http method, path, httpx kwargs)


@dataclass(frozen=True)
class EndpointCase:
    name: str
    permission: str
    setup: Callable[[AsyncClient], Awaitable[SetupResult]]
    success_status: int


def _anon_client(app) -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test/api/v1")


def _bearer_client(app, token: str, farm_id: str | None = None) -> AsyncClient:
    headers = {"Authorization": f"Bearer {token}"}
    if farm_id:
        headers["X-Farm-Id"] = farm_id
    return AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test/api/v1", headers=headers
    )


async def _register(app, phone: str, name: str) -> dict:
    async with _anon_client(app) as c:
        res = await c.post(
            "/auth/register",
            json={
                "phone": phone,
                "password": TEST_PASSWORD,
                "name": name,
                "farm_name": f"{name}'s farm",
            },
        )
        assert res.status_code == 201, res.text
        token = res.json()["access_token"]

    async with _bearer_client(app, token) as c:
        me = (await c.get("/auth/me")).json()

    return {"token": token, "user_id": me["user"]["id"], "farm_id": me["farm"]["id"]}


async def _add_staff(session, *, farm_id: str, user_id: str, permissions: list[str]) -> None:
    session.add(
        FarmMember(
            farm_id=uuid.UUID(farm_id),
            user_id=uuid.UUID(user_id),
            role=FarmRole.STAFF,
            permissions=permissions,
            status=MemberStatus.ACTIVE,
            joined_at=datetime.now(UTC),
        )
    )
    await session.commit()


async def _new_animal(owner: AsyncClient, *, sex: str = "male", name: str = "Case Animal") -> str:
    res = await owner.post("/animals", json={"name": name, "species": "cow", "sex": sex})
    assert res.status_code == 201, res.text
    return res.json()["id"]


# --------------------------------------------------------------------------
# One setup callable per gated endpoint. Each returns a *fresh* resource so
# the four actor calls in one test don't interfere with each other.
# --------------------------------------------------------------------------


async def _setup_animal_create(owner: AsyncClient) -> SetupResult:
    return "post", "/animals", {"json": {"name": "New", "species": "cow", "sex": "male"}}


async def _setup_animal_edit(owner: AsyncClient) -> SetupResult:
    animal_id = await _new_animal(owner)
    return "patch", f"/animals/{animal_id}", {"json": {"name": "Renamed"}}


async def _setup_animal_archive(owner: AsyncClient) -> SetupResult:
    animal_id = await _new_animal(owner)
    return "delete", f"/animals/{animal_id}", {}


async def _setup_weight_log(owner: AsyncClient) -> SetupResult:
    animal_id = await _new_animal(owner)
    return "post", f"/animals/{animal_id}/weights", {"json": {"weight_kg": "10"}}


async def _setup_feed_price_edit(owner: AsyncClient) -> SetupResult:
    return "post", "/feed-items", {"json": {"name_en": "Case Feed", "price_per_kg": "10"}}


async def _setup_feed_log(owner: AsyncClient) -> SetupResult:
    animal_id = await _new_animal(owner)
    items = (await owner.get("/feed-items")).json()
    item_id = items[0]["id"]
    return (
        "post",
        f"/animals/{animal_id}/feed",
        {"json": {"feed_item_id": item_id, "quantity_kg": "1"}},
    )


async def _setup_production_log(owner: AsyncClient) -> SetupResult:
    animal_id = await _new_animal(owner)
    return "post", f"/animals/{animal_id}/production", {"json": {"quantity": "5"}}


async def _setup_health_log(owner: AsyncClient) -> SetupResult:
    animal_id = await _new_animal(owner)
    return "post", f"/animals/{animal_id}/health", {"json": {"kind": "vaccine", "title": "Case"}}


async def _setup_breeding_update(owner: AsyncClient) -> SetupResult:
    animal_id = await _new_animal(owner, sex="female")
    return (
        "put",
        f"/animals/{animal_id}/breeding",
        {"json": {"state": "pregnant", "mated_on": "2026-01-01"}},
    )


async def _setup_photo_upload(owner: AsyncClient) -> SetupResult:
    animal_id = await _new_animal(owner)
    return (
        "post",
        f"/animals/{animal_id}/photos",
        {"files": {"file": ("t.png", b"not-really-a-png", "image/png")}},
    )


async def _setup_listing_manage(owner: AsyncClient) -> SetupResult:
    animal_id = await _new_animal(owner)
    return "post", f"/animals/{animal_id}/listing", {"json": {"asking_price": "1000"}}


async def _setup_finance_view(owner: AsyncClient) -> SetupResult:
    return "get", "/reports/summary", {}


CASES: list[EndpointCase] = [
    EndpointCase("POST /animals", "animal.create", _setup_animal_create, 201),
    EndpointCase("PATCH /animals/{id}", "animal.edit", _setup_animal_edit, 200),
    EndpointCase("DELETE /animals/{id}", "animal.archive", _setup_animal_archive, 204),
    EndpointCase("POST /animals/{id}/weights", "weight.log", _setup_weight_log, 201),
    EndpointCase("POST /feed-items", "feed_price.edit", _setup_feed_price_edit, 201),
    EndpointCase("POST /animals/{id}/feed", "feed.log", _setup_feed_log, 201),
    EndpointCase("POST /animals/{id}/production", "production.log", _setup_production_log, 201),
    EndpointCase("POST /animals/{id}/health", "health.log", _setup_health_log, 201),
    EndpointCase("PUT /animals/{id}/breeding", "animal.edit", _setup_breeding_update, 200),
    EndpointCase("POST /animals/{id}/photos", "photo.upload", _setup_photo_upload, 201),
    EndpointCase("POST /animals/{id}/listing", "listing.manage", _setup_listing_manage, 201),
    EndpointCase("GET /reports/summary", "finance.view", _setup_finance_view, 200),
]


@pytest.mark.parametrize("case", CASES, ids=[c.name for c in CASES])
async def test_permission_matrix(app, session, case: EndpointCase):
    owner_reg = await _register(app, "01700000001", "Owner")
    staff_with_reg = await _register(app, "01700000002", "StaffWith")
    staff_without_reg = await _register(app, "01700000003", "StaffWithout")
    outsider_reg = await _register(app, "01700000004", "Outsider")

    farm_id = owner_reg["farm_id"]
    await _add_staff(
        session, farm_id=farm_id, user_id=staff_with_reg["user_id"], permissions=[case.permission]
    )
    await _add_staff(session, farm_id=farm_id, user_id=staff_without_reg["user_id"], permissions=[])

    async with _bearer_client(app, owner_reg["token"]) as owner:
        method, path, kwargs = await case.setup(owner)
        res = await getattr(owner, method)(path, **kwargs)
        assert res.status_code == case.success_status, f"owner: {res.status_code} {res.text}"

    async with _bearer_client(app, owner_reg["token"]) as owner:
        method, path, kwargs = await case.setup(owner)
    async with _bearer_client(app, staff_with_reg["token"], farm_id) as staff_with:
        res = await getattr(staff_with, method)(path, **kwargs)
        assert res.status_code == case.success_status, f"staff_with: {res.status_code} {res.text}"

    async with _bearer_client(app, owner_reg["token"]) as owner:
        method, path, kwargs = await case.setup(owner)
    async with _bearer_client(app, staff_without_reg["token"], farm_id) as staff_without:
        res = await getattr(staff_without, method)(path, **kwargs)
        assert res.status_code == 403, f"staff_without: {res.status_code} {res.text}"

    async with _bearer_client(app, owner_reg["token"]) as owner:
        method, path, kwargs = await case.setup(owner)
    async with _bearer_client(app, outsider_reg["token"], farm_id) as outsider:
        res = await getattr(outsider, method)(path, **kwargs)
        assert res.status_code == 404, f"outsider: {res.status_code} {res.text}"

    async with _bearer_client(app, owner_reg["token"]) as owner:
        method, path, kwargs = await case.setup(owner)
    async with _anon_client(app) as anon:
        res = await getattr(anon, method)(path, **kwargs)
        assert res.status_code == 401, f"anonymous: {res.status_code} {res.text}"
