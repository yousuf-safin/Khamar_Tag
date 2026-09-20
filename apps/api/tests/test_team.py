"""Team management: invitations, seat limits, member edits, the last-owner
guard applied end-to-end (not just the unit-level test in
test_farm_membership_invariants.py — this goes through the real endpoints).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.core.constants import FarmRole, MemberStatus
from app.models.farm_member import FarmMember
from app.models.invitation import Invitation

TEST_PASSWORD = "khamar123"


def _bearer_client(app, token: str, farm_id: str | None = None) -> AsyncClient:
    headers = {"Authorization": f"Bearer {token}"}
    if farm_id:
        headers["X-Farm-Id"] = farm_id
    return AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test/api/v1", headers=headers
    )


async def _register(app, phone: str, name: str) -> dict:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test/api/v1") as c:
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


async def test_owner_can_invite_and_the_invite_carries_a_url(app, auth, registered):
    farm_id = (await auth.get("/me/farms")).json()[0]["id"]
    res = await auth.post(
        f"/farms/{farm_id}/invitations",
        json={"phone": "01711111111", "permissions": ["weight.log", "feed.log"]},
    )
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["token"] in body["invite_url"]
    assert body["role"] == "staff"


async def test_staff_without_team_manage_cannot_invite(app, auth, session):
    farm_id = (await auth.get("/me/farms")).json()[0]["id"]
    staff = await _register(app, "01722222222", "Karim")
    session.add(
        FarmMember(
            farm_id=farm_id,
            user_id=staff["user_id"],
            role=FarmRole.STAFF,
            permissions=[],
            status=MemberStatus.ACTIVE,
            joined_at=datetime.now(UTC),
        )
    )
    await session.commit()

    async with _bearer_client(app, staff["token"], farm_id) as c:
        res = await c.post(f"/farms/{farm_id}/invitations", json={"phone": "01733333333"})
    assert res.status_code == 403


async def test_a_staff_inviter_cannot_grant_a_permission_they_lack(app, auth, session):
    farm_id = (await auth.get("/me/farms")).json()[0]["id"]
    staff = await _register(app, "01722222222", "Karim")
    session.add(
        FarmMember(
            farm_id=farm_id,
            user_id=staff["user_id"],
            role=FarmRole.STAFF,
            permissions=["team.manage", "weight.log"],
            status=MemberStatus.ACTIVE,
            joined_at=datetime.now(UTC),
        )
    )
    await session.commit()

    async with _bearer_client(app, staff["token"], farm_id) as c:
        # Holds team.manage and weight.log, but not finance.view.
        res = await c.post(
            f"/farms/{farm_id}/invitations",
            json={"phone": "01733333333", "permissions": ["weight.log", "finance.view"]},
        )
    assert res.status_code == 403
    assert "finance.view" in res.json()["detail"]


async def test_accepting_requires_the_invited_phone_number(app, auth, registered):
    farm_id = (await auth.get("/me/farms")).json()[0]["id"]
    invite = (
        await auth.post(f"/farms/{farm_id}/invitations", json={"phone": "01711111111"})
    ).json()

    someone_else = await _register(app, "01799999999", "Not Invited")
    async with _bearer_client(app, someone_else["token"]) as c:
        res = await c.post(f"/invitations/{invite['token']}/accept")
    assert res.status_code == 403


async def test_accepting_joins_the_farm_as_staff(app, auth, registered):
    farm_id = (await auth.get("/me/farms")).json()[0]["id"]
    invite = (
        await auth.post(
            f"/farms/{farm_id}/invitations",
            json={"phone": "01711111111", "permissions": ["weight.log"]},
        )
    ).json()

    invited = await _register(app, "01711111111", "Karim")
    async with _bearer_client(app, invited["token"]) as c:
        res = await c.post(f"/invitations/{invite['token']}/accept")
    assert res.status_code == 200
    body = res.json()
    assert body["id"] == farm_id
    assert body["role"] == "staff"
    assert body["permissions"] == ["weight.log"]

    # And it shows up for that user's own /me/farms now.
    async with _bearer_client(app, invited["token"]) as c:
        farms = (await c.get("/me/farms")).json()
    assert any(f["id"] == farm_id for f in farms)


async def test_accepting_twice_is_refused(app, auth, registered):
    farm_id = (await auth.get("/me/farms")).json()[0]["id"]
    invite = (
        await auth.post(f"/farms/{farm_id}/invitations", json={"phone": "01711111111"})
    ).json()
    invited = await _register(app, "01711111111", "Karim")
    async with _bearer_client(app, invited["token"]) as c:
        first = await c.post(f"/invitations/{invite['token']}/accept")
        assert first.status_code == 200
        second = await c.post(f"/invitations/{invite['token']}/accept")
    assert second.status_code == 409


async def test_an_expired_invitation_is_refused(app, auth, registered, session):
    farm_id = (await auth.get("/me/farms")).json()[0]["id"]
    invite = (
        await auth.post(f"/farms/{farm_id}/invitations", json={"phone": "01711111111"})
    ).json()

    row = (
        await session.execute(select(Invitation).where(Invitation.token == invite["token"]))
    ).scalar_one()
    row.expires_at = datetime.now(UTC) - timedelta(days=1)
    await session.commit()

    invited = await _register(app, "01711111111", "Karim")
    async with _bearer_client(app, invited["token"]) as c:
        res = await c.post(f"/invitations/{invite['token']}/accept")
    assert res.status_code == 410


async def test_the_basic_plan_seat_limit_is_enforced_at_accept_not_at_send(app, auth, registered):
    """basic = 1 owner + 2 staff = 3 total. The owner already fills one seat."""
    farm_id = (await auth.get("/me/farms")).json()[0]["id"]

    invites = []
    for i in range(3):
        res = await auth.post(f"/farms/{farm_id}/invitations", json={"phone": f"0171000000{i}"})
        assert res.status_code == 201, "sending is never blocked by the seat limit"
        invites.append(res.json())

    accepted = 0
    for i, invite in enumerate(invites):
        person = await _register(app, f"0171000000{i}", f"Person{i}")
        async with _bearer_client(app, person["token"]) as c:
            res = await c.post(f"/invitations/{invite['token']}/accept")
        if res.status_code == 200:
            accepted += 1
        else:
            assert res.status_code == 409
            assert "plan" in res.json()["detail"].lower() or "Basic" in res.json()["detail"]

    # Owner + 2 accepted staff = 3, the plan's max. The third acceptance fails.
    assert accepted == 2


async def test_removing_the_only_owner_is_refused(app, auth, registered, session):
    farm_id = (await auth.get("/me/farms")).json()[0]["id"]
    members = (await auth.get(f"/farms/{farm_id}/members")).json()
    owner_member = next(m for m in members if m["role"] == "owner")

    res = await auth.delete(f"/farms/{farm_id}/members/{owner_member['id']}")
    assert res.status_code == 409


async def test_removing_a_staff_member_is_fine(app, auth, registered, session):
    farm_id = (await auth.get("/me/farms")).json()[0]["id"]
    staff = await _register(app, "01722222222", "Karim")
    session.add(
        FarmMember(
            farm_id=farm_id,
            user_id=staff["user_id"],
            role=FarmRole.STAFF,
            permissions=[],
            status=MemberStatus.ACTIVE,
            joined_at=datetime.now(UTC),
        )
    )
    await session.commit()

    members = (await auth.get(f"/farms/{farm_id}/members")).json()
    staff_member = next(m for m in members if m["role"] == "staff")

    res = await auth.delete(f"/farms/{farm_id}/members/{staff_member['id']}")
    assert res.status_code == 204
