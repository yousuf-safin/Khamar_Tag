"""Rule 5: the buyer page carries the record and none of the farm's money.

The point of the product is that a buyer can trust the record. The point of
this file is that trusting it costs the farmer nothing — no purchase price, no
feed or medicine cost, no margin, and no personal contact details, however the
routes are wired later.
"""

import json
from decimal import Decimal

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio

# Every key that must never appear anywhere in a public response body.
FORBIDDEN_KEYS = {
    "purchase_price",
    "purchase_date",
    "feed_cost",
    "feed_cost_per_day",
    "medicine_cost",
    "cost_per_kg_gain",
    "cost_per_kg_live",
    "lifetime_cost",
    "lifetime_days",
    "profit_at_asking_price",
    "net",
    "income",
    "pnl",
    "is_fattening",
    "phone",
    "buyer_phone",
    "password_hash",
    "farm_id",
    "owner_id",
    "user_id",
    "id",
}

# Values from the fixtures below that must not leak, whatever key they hide behind.
FORBIDDEN_VALUES = {"96000", "01712345678", "72000", "114"}


def walk_keys(node, found=None):
    found = set() if found is None else found
    if isinstance(node, dict):
        for key, value in node.items():
            found.add(key)
            walk_keys(value, found)
    elif isinstance(node, list):
        for item in node:
            walk_keys(item, found)
    return found


@pytest.fixture
async def public_cow(auth: AsyncClient, cow, feed_items) -> dict:
    """Lalu, fully recorded and listed: history, vaccines, cost, a margin."""
    animal_id = cow["id"]
    for on, kg in [("2026-08-06", "347"), ("2026-09-04", "372")]:
        await auth.post(f"/animals/{animal_id}/weights", json={"recorded_on": on, "weight_kg": kg})
    await auth.post(
        f"/animals/{animal_id}/feed",
        json={"feed_item_id": feed_items["Rice bran"], "quantity_kg": "3"},
    )
    await auth.post(
        f"/animals/{animal_id}/health",
        json={
            "occurred_on": "2026-03-10",
            "kind": "vaccine",
            "title": "FMD first dose",
            "cost": "450",
            "next_due_on": "2027-03-10",
        },
    )
    await auth.post(f"/animals/{animal_id}/listing", json={"asking_price": "168000"})
    return cow


# --- what the buyer does get -------------------------------------------


async def test_the_public_page_needs_no_token(client: AsyncClient, public_cow):
    """No app, no account — the whole reason the QR works at a haat."""
    assert "Authorization" not in client.headers
    res = await client.get(f"/public/animals/{public_cow['tag']}")
    assert res.status_code == 200


async def test_it_carries_the_record_a_buyer_came_for(client: AsyncClient, public_cow):
    body = (await client.get(f"/public/animals/{public_cow['tag']}")).json()
    assert body["tag"] == public_cow["tag"]
    assert body["name"] == "Lalu"
    assert body["breed"] == "Sahiwal"
    assert body["age_days"] > 600
    assert Decimal(body["latest_weight_kg"]) == Decimal("372")
    assert body["weigh_in_count"] == 2
    assert len(body["weight_history"]) == 2
    assert body["vaccinations"][0]["title"] == "FMD first dose"
    assert Decimal(body["asking_price"]) == Decimal("168000.00")
    assert body["for_sale"] is True


async def test_weight_history_is_in_date_order(client: AsyncClient, public_cow):
    body = (await client.get(f"/public/animals/{public_cow['tag']}")).json()
    dates = [p["recorded_on"] for p in body["weight_history"]]
    assert dates == sorted(dates)


async def test_the_seller_is_a_name_and_a_district_only(client: AsyncClient, public_cow):
    seller = (await client.get(f"/public/animals/{public_cow['tag']}")).json()["seller"]
    assert seller["name"] == "Rahima Khatun"
    assert seller["district"] == "Mymensingh"
    assert seller["animals_on_record"] == 1
    assert set(seller) == {"name", "district", "animals_on_record", "keeping_records_since"}


async def test_production_and_offspring_are_shown_for_a_female(
    client: AsyncClient, auth: AsyncClient
):
    kali = (
        await auth.post("/animals", json={"name": "Kali", "species": "cow", "sex": "female"})
    ).json()
    await auth.post(f"/animals/{kali['id']}/production", json={"quantity": "9"})
    await auth.put(
        f"/animals/{kali['id']}/breeding",
        json={"delivered_on": "2026-04-02", "offspring_count": 1},
    )

    body = (await client.get(f"/public/animals/{kali['tag']}")).json()
    assert Decimal(body["production_per_day"]) == Decimal("9")
    assert body["production_kind"] == "milk"
    assert body["offspring_count"] == 1


async def test_an_unknown_tag_is_a_404(client: AsyncClient):
    assert (await client.get("/public/animals/CW-9999")).status_code == 404


async def test_the_qr_image_is_a_png(client: AsyncClient, public_cow):
    res = await client.get(f"/public/animals/{public_cow['tag']}/qr.png")
    assert res.status_code == 200
    assert res.headers["content-type"] == "image/png"
    assert res.content[:8] == b"\x89PNG\r\n\x1a\n"


# --- what the buyer must never get (rule 5) -----------------------------


async def test_no_private_key_appears_anywhere_in_the_response(client: AsyncClient, public_cow):
    body = (await client.get(f"/public/animals/{public_cow['tag']}")).json()
    leaked = walk_keys(body) & FORBIDDEN_KEYS
    assert leaked == set(), f"public response leaked {sorted(leaked)}"


async def test_no_private_value_appears_anywhere_in_the_response(client: AsyncClient, public_cow):
    """Belt and braces: catch a cost that got renamed on its way out."""
    raw = json.dumps((await client.get(f"/public/animals/{public_cow['tag']}")).json())
    for value in FORBIDDEN_VALUES:
        assert value not in raw, f"public response leaked the value {value}"


async def test_the_response_has_exactly_the_fields_it_should(client: AsyncClient, public_cow):
    """A new field must be added here deliberately, not by accident."""
    body = (await client.get(f"/public/animals/{public_cow['tag']}")).json()
    assert set(body) == {
        "tag",
        "name",
        "species",
        "species_icon",
        "animal_group",
        "normal_gain_low",
        "normal_gain_high",
        "breed",
        "sex",
        "date_of_birth",
        "age_days",
        "head_count",
        "latest_weight_kg",
        "latest_weight_on",
        "weigh_in_count",
        "weight_history",
        "photo_months",
        "photo_urls",
        "vaccinations",
        "production_per_day",
        "production_kind",
        "offspring_count",
        "expected_delivery_on",
        "for_sale",
        "asking_price",
        "seller",
        "public_url",
    }


async def test_health_records_are_stripped_of_their_cost(client: AsyncClient, public_cow):
    body = (await client.get(f"/public/animals/{public_cow['tag']}")).json()
    for record in body["vaccinations"]:
        assert set(record) == {"occurred_on", "kind", "title"}


async def test_weight_points_carry_nothing_but_the_weight(client: AsyncClient, public_cow):
    body = (await client.get(f"/public/animals/{public_cow['tag']}")).json()
    for point in body["weight_history"]:
        assert set(point) == {"recorded_on", "weight_kg"}


async def test_the_private_view_does_show_the_margin(auth: AsyncClient, public_cow):
    """The mirror of the rule: the farmer's own view keeps every number."""
    detail = (await auth.get(f"/animals/{public_cow['id']}")).json()
    assert Decimal(detail["purchase_price"]) == Decimal("96000.00")
    assert detail["profit_at_asking_price"] is not None
    assert detail["pnl"]["feed_cost"] is not None


async def test_an_archived_animal_disappears_from_the_public_page(
    auth: AsyncClient, client: AsyncClient, public_cow
):
    await auth.delete(f"/animals/{public_cow['id']}")
    assert (await client.get(f"/public/animals/{public_cow['tag']}")).status_code == 404
