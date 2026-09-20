"""PATCH /animals/{id}/tag: owner only, unique per farm, and the old tag
keeps resolving on the public page (301 to the new one)."""

from __future__ import annotations

from datetime import UTC, datetime

from httpx import ASGITransport, AsyncClient

from app.core.constants import FarmRole, MemberStatus
from app.models.farm_member import FarmMember

TEST_PASSWORD = "khamar123"


async def test_owner_can_retag_an_animal(auth: AsyncClient, cow):
    old_tag = cow["tag"]
    res = await auth.patch(f"/animals/{cow['id']}/tag", json={"tag": "TK-CW-9999"})
    assert res.status_code == 200
    assert res.json()["tag"] == "TK-CW-9999"

    # It's really renamed, not just echoed back.
    fetched = await auth.get(f"/animals/{cow['id']}")
    assert fetched.json()["tag"] == "TK-CW-9999"
    assert fetched.json()["tag"] != old_tag


async def test_retagging_to_a_tag_already_in_use_is_refused(auth: AsyncClient, cow):
    other = await auth.post("/animals", json={"name": "Goat", "species": "goat", "sex": "male"})
    other_tag = other.json()["tag"]
    res = await auth.patch(f"/animals/{cow['id']}/tag", json={"tag": other_tag})
    assert res.status_code == 409


async def test_staff_cannot_retag_regardless_of_permissions(app, auth, session, cow):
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
            # Every permission there is — still not enough to retag.
            permissions=["animal.create", "animal.edit", "animal.archive"],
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
        res = await staff_client.patch(f"/animals/{cow['id']}/tag", json={"tag": "TK-CW-9999"})
    assert res.status_code == 403


async def test_the_old_tag_redirects_to_the_new_one_on_the_public_page(
    client: AsyncClient, auth: AsyncClient, cow
):
    old_tag = cow["tag"]
    await auth.patch(f"/animals/{cow['id']}/tag", json={"tag": "TK-CW-9999"})

    res = await client.get(f"/public/animals/{old_tag}", follow_redirects=False)
    assert res.status_code == 301
    assert res.headers["location"].endswith("/public/animals/TK-CW-9999")

    followed = await client.get(f"/public/animals/{old_tag}", follow_redirects=True)
    assert followed.status_code == 200
    assert followed.json()["tag"] == "TK-CW-9999"


async def test_an_unrelated_unknown_tag_is_a_plain_404(client: AsyncClient):
    res = await client.get("/public/animals/NO-SUCH-TAG")
    assert res.status_code == 404
