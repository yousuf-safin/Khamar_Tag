"""GET/PATCH /farms/{id}/settings — name, district, tag prefix, plan and seat
usage. Owner only (farm.settings)."""

from __future__ import annotations

from datetime import UTC, datetime

from httpx import ASGITransport, AsyncClient

from app.core.constants import FarmRole, MemberStatus
from app.models.farm_member import FarmMember

TEST_PASSWORD = "khamar123"


async def test_get_settings_reports_plan_and_seat_usage(auth: AsyncClient):
    farm_id = (await auth.get("/me/farms")).json()[0]["id"]
    res = await auth.get(f"/farms/{farm_id}/settings")
    assert res.status_code == 200
    body = res.json()
    assert body["name"] == "Trishal Khamar"
    assert body["tag_prefix"] == "TK"
    assert body["plan_code"] == "basic"
    assert body["max_members"] == 3
    assert body["member_count"] == 1  # just the owner so far
    assert body["animal_count"] == 0


async def test_patch_settings_updates_name_and_tag_prefix(auth: AsyncClient):
    farm_id = (await auth.get("/me/farms")).json()[0]["id"]
    res = await auth.patch(
        f"/farms/{farm_id}/settings", json={"name": "Rahima Dairy Farm", "tag_prefix": "rdf"}
    )
    assert res.status_code == 200
    body = res.json()
    assert body["name"] == "Rahima Dairy Farm"
    assert body["tag_prefix"] == "RDF"  # normalised to uppercase


async def test_changing_the_prefix_does_not_rewrite_existing_tags(auth: AsyncClient, cow):
    farm_id = (await auth.get("/me/farms")).json()[0]["id"]
    original_tag = cow["tag"]
    await auth.patch(f"/farms/{farm_id}/settings", json={"tag_prefix": "NEW"})

    res = await auth.get(f"/animals/{cow['id']}")
    assert res.json()["tag"] == original_tag

    # But a newly created animal picks up the new prefix.
    second = await auth.post("/animals", json={"name": "Someone", "species": "cow", "sex": "male"})
    assert second.json()["tag"].startswith("NEW-CW-")


async def test_patch_settings_merges_the_settings_bag(auth: AsyncClient):
    farm_id = (await auth.get("/me/farms")).json()[0]["id"]
    await auth.patch(f"/farms/{farm_id}/settings", json={"settings": {"a": 1}})
    res = await auth.patch(f"/farms/{farm_id}/settings", json={"settings": {"b": 2}})
    assert res.json()["settings"] == {"a": 1, "b": 2}


async def test_staff_without_farm_settings_permission_is_refused(app, auth, session):
    farm_id = (await auth.get("/me/farms")).json()[0]["id"]
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test/api/v1") as anon:
        res = await anon.post(
            "/auth/register",
            json={
                "phone": "01722222222",
                "password": TEST_PASSWORD,
                "name": "Karim",
                "farm_name": "Karim's farm",
            },
        )
        staff_token = res.json()["access_token"]
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test/api/v1",
        headers={"Authorization": f"Bearer {staff_token}"},
    ) as c:
        staff_user_id = (await c.get("/auth/me")).json()["user"]["id"]

    session.add(
        FarmMember(
            farm_id=farm_id,
            user_id=staff_user_id,
            role=FarmRole.STAFF,
            permissions=[],
            status=MemberStatus.ACTIVE,
            joined_at=datetime.now(UTC),
        )
    )
    await session.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test/api/v1",
        headers={"Authorization": f"Bearer {staff_token}", "X-Farm-Id": farm_id},
    ) as staff_client:
        res = await staff_client.get(f"/farms/{farm_id}/settings")
    assert res.status_code == 403
