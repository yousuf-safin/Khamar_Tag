"""finance.view gates the animal detail payload at the API, not the UI.

A staff member without it must never receive purchase_price, the profit tab,
or feed_cost_per_day on the wire — nulled out, not merely hidden client-side.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from httpx import ASGITransport, AsyncClient

from app.core.constants import FarmRole, MemberStatus
from app.models.farm_member import FarmMember

FORBIDDEN_WHEN_BLIND = (
    "purchase_price",
    "feed_cost_per_day",
    "pnl",
    "cost_per_kg_gain",
    "lifetime_cost",
    "lifetime_feed_cost",
    "lifetime_medicine_cost",
    "lifetime_days",
    "cost_per_kg_live",
    "profit_at_asking_price",
)


async def test_staff_without_finance_view_sees_no_cost_data_on_animal_detail(
    app, session, auth, cow
):
    me = (await auth.get("/auth/me")).json()
    farm_id = me["farm"]["id"]

    transport = ASGITransport(app=app)

    # A second account (its own separate farm), added to the primary farm as
    # staff with every write permission except finance.view.
    async with AsyncClient(transport=transport, base_url="http://test/api/v1") as anon:
        res = await anon.post(
            "/auth/register",
            json={
                "phone": "01799999999",
                "password": "khamar123",
                "name": "Karim",
                "farm_name": "Karim's own farm",
            },
        )
        assert res.status_code == 201, res.text
        staff_token = res.json()["access_token"]

    async with AsyncClient(
        transport=transport,
        base_url="http://test/api/v1",
        headers={"Authorization": f"Bearer {staff_token}"},
    ) as c:
        staff_user_id = (await c.get("/auth/me")).json()["user"]["id"]

    session.add(
        FarmMember(
            farm_id=uuid.UUID(farm_id),
            user_id=uuid.UUID(staff_user_id),
            role=FarmRole.STAFF,
            permissions=[
                "animal.create",
                "animal.edit",
                "weight.log",
                "feed.log",
                "production.log",
                "health.log",
                "photo.upload",
                "listing.manage",
            ],
            status=MemberStatus.ACTIVE,
            joined_at=datetime.now(UTC),
        )
    )
    await session.commit()

    async with AsyncClient(
        transport=transport,
        base_url="http://test/api/v1",
        headers={"Authorization": f"Bearer {staff_token}", "X-Farm-Id": farm_id},
    ) as staff_client:
        res = await staff_client.get(f"/animals/{cow['id']}")
    assert res.status_code == 200, res.text
    body = res.json()

    for field in FORBIDDEN_WHEN_BLIND:
        assert body[field] is None, (
            f"{field} leaked to a member without finance.view: {body[field]}"
        )

    # Confirms the owner (who holds finance.view implicitly) still sees it —
    # otherwise this test could pass by coincidence (e.g. the field never populated).
    owner_res = await auth.get(f"/animals/{cow['id']}")
    assert owner_res.status_code == 200
    owner_body = owner_res.json()
    assert owner_body["purchase_price"] is not None
    assert owner_body["pnl"] is not None
