"""Profile, password, and the farms a user belongs to."""

from __future__ import annotations

from httpx import AsyncClient


async def test_get_me_returns_the_profile(auth: AsyncClient, registered):
    res = await auth.get("/me")
    assert res.status_code == 200
    body = res.json()
    assert body["phone"] == "01712345678"
    assert body["name"] == "Rahima Khatun"
    assert body["language"] == "bn"
    assert body["photo_url"] is None


async def test_patch_me_updates_the_editable_fields(auth: AsyncClient):
    res = await auth.patch(
        "/me", json={"display_name": "Rahima Apa", "language": "en", "district": "Bogura"}
    )
    assert res.status_code == 200
    body = res.json()
    assert body["display_name"] == "Rahima Apa"
    assert body["language"] == "en"
    assert body["district"] == "Bogura"
    # Untouched fields survive a partial update.
    assert body["name"] == "Rahima Khatun"


async def test_wrong_current_password_is_rejected(auth: AsyncClient):
    res = await auth.post(
        "/me/password", json={"current_password": "nope", "new_password": "newpass123"}
    )
    assert res.status_code == 400


async def test_changing_password_lets_the_new_one_log_in(auth: AsyncClient, client: AsyncClient):
    res = await auth.post(
        "/me/password", json={"current_password": "khamar123", "new_password": "newpass123"}
    )
    assert res.status_code == 200

    old = await client.post("/auth/login", json={"phone": "01712345678", "password": "khamar123"})
    assert old.status_code == 401

    new = await client.post("/auth/login", json={"phone": "01712345678", "password": "newpass123"})
    assert new.status_code == 200


async def test_my_farms_lists_the_one_farm_with_owner_role(auth: AsyncClient):
    res = await auth.get("/me/farms")
    assert res.status_code == 200
    farms = res.json()
    assert len(farms) == 1
    assert farms[0]["role"] == "owner"
    assert farms[0]["name"] == "Trishal Khamar"


async def test_switching_to_a_farm_im_not_a_member_of_is_refused(auth: AsyncClient):
    res = await auth.post("/me/farms/00000000-0000-0000-0000-000000000000/switch")
    assert res.status_code == 404


async def test_switching_to_my_own_farm_succeeds(auth: AsyncClient):
    mine = (await auth.get("/me/farms")).json()[0]
    res = await auth.post(f"/me/farms/{mine['id']}/switch")
    assert res.status_code == 200
    assert res.json()["id"] == mine["id"]
