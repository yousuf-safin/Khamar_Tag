"""The authenticated surface: auth, animals, the four log types, reports."""

from decimal import Decimal

import pytest
from httpx import AsyncClient

from tests.conftest import TEST_PASSWORD, TEST_PHONE

pytestmark = pytest.mark.asyncio


# --- auth ---------------------------------------------------------------


async def test_register_returns_a_token_and_creates_a_farm(client: AsyncClient, registered):
    assert registered["token_type"] == "bearer"
    client.headers["Authorization"] = f"Bearer {registered['access_token']}"
    me = (await client.get("/auth/me")).json()
    assert me["user"]["phone"] == TEST_PHONE
    assert me["farm"]["name"] == "Trishal Khamar"


async def test_registering_seeds_the_farms_own_feed_catalogue(feed_items):
    """A farm with no feed prices cannot log feed, so this is not optional."""
    assert "Rice bran" in feed_items
    assert len(feed_items) == 8


async def test_a_phone_number_can_only_register_once(client: AsyncClient, registered):
    res = await client.post(
        "/auth/register", json={"phone": TEST_PHONE, "password": "other123", "name": "Someone"}
    )
    assert res.status_code == 409


async def test_phone_numbers_are_normalised(client: AsyncClient, registered):
    """+8801712345678 and 01712345678 are the same farmer."""
    res = await client.post(
        "/auth/login", json={"phone": "+8801712345678", "password": TEST_PASSWORD}
    )
    assert res.status_code == 200


async def test_a_malformed_phone_number_is_rejected(client: AsyncClient):
    res = await client.post(
        "/auth/register", json={"phone": "12345", "password": "khamar123", "name": "X"}
    )
    assert res.status_code == 422


async def test_login_with_the_wrong_password_does_not_say_which_half_was_wrong(
    client: AsyncClient, registered
):
    res = await client.post("/auth/login", json={"phone": TEST_PHONE, "password": "nope"})
    assert res.status_code == 401
    assert res.json()["detail"] == "Wrong phone number or password"


async def test_the_herd_needs_a_token(client: AsyncClient):
    assert (await client.get("/animals")).status_code == 401


async def test_a_junk_token_is_rejected(client: AsyncClient):
    client.headers["Authorization"] = "Bearer not-a-jwt"
    assert (await client.get("/animals")).status_code == 401


# --- animals ------------------------------------------------------------


async def test_creating_an_animal_generates_a_tag(auth: AsyncClient, cow):
    """Numbering starts at one per farm: TK is "Trishal Khamar"'s own prefix,
    suggested at registration (see services/tagging.py)."""
    assert cow["tag"] == "TK-CW-0001"
    assert cow["public_url"].endswith("/a/TK-CW-0001")


async def test_tags_count_up_per_species(auth: AsyncClient, cow):
    goat = await auth.post("/animals", json={"name": "Chotu", "species": "goat", "sex": "male"})
    second_cow = await auth.post(
        "/animals", json={"name": "Kali", "species": "cow", "sex": "female"}
    )
    assert goat.json()["tag"] == "TK-GT-0001"
    assert second_cow.json()["tag"] == "TK-CW-0002"


async def test_a_duplicate_tag_on_the_same_farm_is_refused(auth: AsyncClient, cow):
    res = await auth.post(
        "/animals", json={"name": "Impostor", "species": "cow", "sex": "male", "tag": "TK-CW-0001"}
    )
    assert res.status_code == 409


async def test_a_female_starts_with_a_breeding_record(auth: AsyncClient):
    res = await auth.post("/animals", json={"name": "Kali", "species": "cow", "sex": "female"})
    assert res.json()["breeding"]["state"] == "dry"


async def test_a_flock_starts_laying(auth: AsyncClient):
    res = await auth.post(
        "/animals",
        json={"name": "Shed 2 flock", "species": "hen", "sex": "female", "head_count": 60},
    )
    assert res.json()["breeding"]["state"] == "laying"


async def test_a_male_has_no_breeding_record(auth: AsyncClient, cow):
    assert cow["breeding"] is None


async def test_the_weight_given_on_the_add_screen_becomes_the_first_weigh_in(auth: AsyncClient):
    res = await auth.post(
        "/animals",
        json={"name": "Chotu", "species": "goat", "sex": "male", "weight_kg": "12.1"},
    )
    body = res.json()
    assert Decimal(body["latest_weight_kg"]) == Decimal("12.100")
    assert body["growth"]["weigh_in_count"] == 1


async def test_a_client_generated_id_is_kept(auth: AsyncClient):
    """Entries made offline must keep the id they were created with."""
    given = "11111111-2222-3333-4444-555555555555"
    res = await auth.post(
        "/animals", json={"id": given, "name": "Rani", "species": "goat", "sex": "female"}
    )
    assert res.json()["id"] == given


async def test_deleting_archives_rather_than_destroys(auth: AsyncClient, cow):
    assert (await auth.delete(f"/animals/{cow['id']}")).status_code == 204
    assert cow["id"] not in [a["id"] for a in (await auth.get("/animals")).json()]
    detail = await auth.get(f"/animals/{cow['id']}")
    assert detail.json()["status"] == "archived"


async def test_the_herd_list_filters_by_species_and_sex(auth: AsyncClient, cow):
    await auth.post("/animals", json={"name": "Rani", "species": "goat", "sex": "female"})
    assert len((await auth.get("/animals?species=cow")).json()) == 1
    assert len((await auth.get("/animals?sex=female")).json()) == 1
    assert len((await auth.get("/animals")).json()) == 2


async def test_one_farmer_cannot_read_anothers_animal(client: AsyncClient, auth, cow):
    other = await client.post(
        "/auth/register",
        json={"phone": "01811111111", "password": "other123", "name": "Karim"},
    )
    client.headers["Authorization"] = f"Bearer {other.json()['access_token']}"
    assert (await client.get(f"/animals/{cow['id']}")).status_code == 404


# --- logging the four things -------------------------------------------


async def test_weights_and_adg(auth: AsyncClient, cow):
    for on, kg in [("2026-08-06", "347"), ("2026-09-04", "372")]:
        res = await auth.post(
            f"/animals/{cow['id']}/weights", json={"recorded_on": on, "weight_kg": kg}
        )
        assert res.status_code == 201

    detail = (await auth.get(f"/animals/{cow['id']}")).json()
    assert Decimal(detail["latest_weight_kg"]) == Decimal("372")
    assert Decimal(detail["adg"]) == Decimal("0.8621")
    assert detail["growth"]["below_normal"] is False


async def test_feed_cost_is_snapshotted_from_the_farms_price(auth: AsyncClient, cow, feed_items):
    res = await auth.post(
        f"/animals/{cow['id']}/feed",
        json={"feed_item_id": feed_items["Rice bran"], "quantity_kg": "3"},
    )
    assert res.status_code == 201
    assert Decimal(res.json()["cost"]) == Decimal("114.00")  # 3 kg x 38
    assert res.json()["feed_name_bn"] == "কুঁড়া"


async def test_changing_a_feed_price_leaves_past_entries_alone(auth: AsyncClient, cow, feed_items):
    rice = feed_items["Rice bran"]
    first = await auth.post(
        f"/animals/{cow['id']}/feed", json={"feed_item_id": rice, "quantity_kg": "3"}
    )
    await auth.patch(f"/feed-items/{rice}", json={"price_per_kg": "50"})
    second = await auth.post(
        f"/animals/{cow['id']}/feed", json={"feed_item_id": rice, "quantity_kg": "3"}
    )

    assert Decimal(first.json()["cost"]) == Decimal("114.00")
    assert Decimal(second.json()["cost"]) == Decimal("150.00")
    entries = (await auth.get(f"/animals/{cow['id']}/feed")).json()
    assert sorted(Decimal(e["cost"]) for e in entries) == [Decimal("114.00"), Decimal("150.00")]


async def test_feed_from_another_farms_catalogue_is_refused(
    client: AsyncClient, auth, cow, feed_items
):
    other = await client.post(
        "/auth/register",
        json={"phone": "01811111111", "password": "other123", "name": "Karim"},
    )
    client.headers["Authorization"] = f"Bearer {other.json()['access_token']}"
    theirs = (await client.get("/feed-items")).json()[0]["id"]
    res = await auth.post(
        f"/animals/{cow['id']}/feed", json={"feed_item_id": theirs, "quantity_kg": "3"}
    )
    assert res.status_code == 404


async def test_milk_defaults_to_the_species_kind_and_rate(auth: AsyncClient):
    kali = (
        await auth.post("/animals", json={"name": "Kali", "species": "cow", "sex": "female"})
    ).json()
    res = await auth.post(f"/animals/{kali['id']}/production", json={"quantity": "8.5"})
    body = res.json()
    assert body["kind"] == "milk"
    assert Decimal(body["unit_price"]) == Decimal("72.00")
    assert Decimal(body["value"]) == Decimal("612.00")


async def test_eggs_default_to_the_egg_rate(auth: AsyncClient):
    flock = (
        await auth.post(
            "/animals",
            json={"name": "Shed 2", "species": "hen", "sex": "female", "head_count": 60},
        )
    ).json()
    res = await auth.post(f"/animals/{flock['id']}/production", json={"quantity": "44"})
    assert res.json()["kind"] == "egg"
    assert Decimal(res.json()["unit_price"]) == Decimal("12.00")


async def test_saving_todays_milk_twice_corrects_rather_than_doubles(auth: AsyncClient):
    kali = (
        await auth.post("/animals", json={"name": "Kali", "species": "cow", "sex": "female"})
    ).json()
    await auth.post(
        f"/animals/{kali['id']}/production", json={"recorded_on": "2026-09-09", "quantity": "8.5"}
    )
    await auth.post(
        f"/animals/{kali['id']}/production", json={"recorded_on": "2026-09-09", "quantity": "9"}
    )
    entries = (await auth.get(f"/animals/{kali['id']}/production")).json()
    assert len(entries) == 1
    assert Decimal(entries[0]["quantity"]) == Decimal("9")


async def test_lay_rate_is_reported_for_a_flock(auth: AsyncClient):
    flock = (
        await auth.post(
            "/animals",
            json={"name": "Shed 2", "species": "hen", "sex": "female", "head_count": 60},
        )
    ).json()
    await auth.post(f"/animals/{flock['id']}/production", json={"quantity": "44"})
    detail = (await auth.get(f"/animals/{flock['id']}")).json()
    assert Decimal(detail["breeding"]["lay_rate_percent"]) == Decimal("73.3")


async def test_health_records_carry_the_next_due_date(auth: AsyncClient, cow):
    res = await auth.post(
        f"/animals/{cow['id']}/health",
        json={
            "occurred_on": "2026-03-10",
            "kind": "vaccine",
            "title": "FMD first dose",
            "cost": "450",
            "next_due_on": "2026-09-10",
        },
    )
    assert res.status_code == 201
    assert res.json()["next_due_on"] == "2026-09-10"


async def test_recording_a_mating_sets_the_delivery_date(auth: AsyncClient):
    shanti = (
        await auth.post("/animals", json={"name": "Shanti", "species": "cow", "sex": "female"})
    ).json()
    res = await auth.put(f"/animals/{shanti['id']}/breeding", json={"mated_on": "2026-04-18"})
    body = res.json()
    assert body["state"] == "pregnant"
    assert body["expected_delivery_on"] == "2027-01-26"


async def test_a_male_cannot_be_given_a_breeding_record(auth: AsyncClient, cow):
    res = await auth.put(f"/animals/{cow['id']}/breeding", json={"mated_on": "2026-04-18"})
    assert res.status_code == 400


# --- listings -----------------------------------------------------------


async def test_listing_shows_the_private_margin_to_the_farmer(auth: AsyncClient, cow):
    await auth.post(
        f"/animals/{cow['id']}/weights", json={"recorded_on": "2026-09-04", "weight_kg": "372"}
    )
    res = await auth.post(f"/animals/{cow['id']}/listing", json={"asking_price": "168000"})
    body = res.json()
    assert body["for_sale"] is True
    # 168000 asked, 96000 paid, nothing else spent yet.
    assert Decimal(body["profit_at_asking_price"]) == Decimal("72000.00")


async def test_relisting_changes_the_price_rather_than_stacking_listings(auth: AsyncClient, cow):
    await auth.post(f"/animals/{cow['id']}/listing", json={"asking_price": "168000"})
    res = await auth.post(f"/animals/{cow['id']}/listing", json={"asking_price": "175000"})
    assert Decimal(res.json()["asking_price"]) == Decimal("175000.00")
    assert len((await auth.get("/listings")).json()) == 1


async def test_delisting_removes_it_from_the_sell_page(auth: AsyncClient, cow):
    await auth.post(f"/animals/{cow['id']}/listing", json={"asking_price": "168000"})
    res = await auth.delete(f"/animals/{cow['id']}/listing")
    assert res.json()["for_sale"] is False
    assert (await auth.get("/listings")).json() == []


async def test_for_sale_filter(auth: AsyncClient, cow):
    await auth.post("/animals", json={"name": "Kali", "species": "cow", "sex": "female"})
    await auth.post(f"/animals/{cow['id']}/listing", json={"asking_price": "168000"})
    assert len((await auth.get("/animals?for_sale=true")).json()) == 1
    assert len((await auth.get("/animals?for_sale=false")).json()) == 1


# --- reports ------------------------------------------------------------


async def test_farm_summary_adds_up_feed_medicine_and_income(auth: AsyncClient, cow, feed_items):
    kali = (
        await auth.post("/animals", json={"name": "Kali", "species": "cow", "sex": "female"})
    ).json()
    await auth.post(
        f"/animals/{cow['id']}/feed",
        json={"feed_item_id": feed_items["Rice bran"], "quantity_kg": "3"},
    )
    await auth.post(
        f"/animals/{cow['id']}/health",
        json={"kind": "deworming", "title": "Albendazole", "cost": "180"},
    )
    await auth.post(f"/animals/{kali['id']}/production", json={"quantity": "9"})

    summary = (await auth.get("/reports/summary?days=30")).json()
    assert summary["animal_count"] == 2
    assert Decimal(summary["feed_cost"]) == Decimal("114.00")
    assert Decimal(summary["medicine_cost"]) == Decimal("180.00")
    assert Decimal(summary["income"]) == Decimal("648.00")
    assert Decimal(summary["net"]) == Decimal("354.00")
    assert Decimal(summary["milk_litres"]) == Decimal("9")
    assert len(summary["feed_prices"]) == 8


async def test_a_fattening_animal_is_flagged_so_the_ui_does_not_call_it_a_loss(
    auth: AsyncClient, cow, feed_items
):
    await auth.post(
        f"/animals/{cow['id']}/feed",
        json={"feed_item_id": feed_items["Rice bran"], "quantity_kg": "3"},
    )
    summary = (await auth.get("/reports/summary")).json()
    line = next(a for a in summary["per_animal"] if a["tag"] == "TK-CW-0001")
    assert line["is_fattening"] is True
    assert Decimal(line["net"]) < 0


async def test_alerts_cover_vaccines_deliveries_and_missed_weigh_ins(auth: AsyncClient, cow):
    await auth.post(
        f"/animals/{cow['id']}/health",
        json={
            "occurred_on": "2026-03-10",
            "kind": "vaccine",
            "title": "FMD first dose",
            "next_due_on": "2026-09-12",
        },
    )
    shanti = (
        await auth.post("/animals", json={"name": "Shanti", "species": "cow", "sex": "female"})
    ).json()
    # Mated 10 January, so she is due 20 October — inside the 45-day window.
    await auth.put(f"/animals/{shanti['id']}/breeding", json={"mated_on": "2026-01-10"})

    body = (await auth.get("/reports/alerts")).json()
    kinds = {a["kind"] for a in body["alerts"]}
    assert "vaccine" in kinds
    assert "delivery" in kinds
    # Neither animal has been weighed, so both want weighing.
    assert len([a for a in body["alerts"] if a["kind"] == "weigh_in"]) == 2


async def test_an_overdue_alert_sorts_first(auth: AsyncClient, cow):
    await auth.post(
        f"/animals/{cow['id']}/health",
        json={"kind": "vaccine", "title": "FMD", "next_due_on": "2026-08-01"},
    )
    body = (await auth.get("/reports/alerts")).json()
    assert body["alerts"][0]["overdue"] is True


async def test_herd_stats_tiles(auth: AsyncClient, cow, feed_items):
    flock = (
        await auth.post(
            "/animals",
            json={"name": "Shed 2", "species": "hen", "sex": "female", "head_count": 60},
        )
    ).json()
    await auth.post(
        f"/animals/{cow['id']}/feed",
        json={"feed_item_id": feed_items["Rice bran"], "quantity_kg": "3"},
    )
    await auth.post(f"/animals/{flock['id']}/production", json={"quantity": "44"})

    stats = (await auth.get("/reports/herd-stats")).json()
    assert stats["animal_count"] == 2
    assert Decimal(stats["feed_cost_today"]) == Decimal("114.00")
    assert Decimal(stats["egg_count_today"]) == Decimal("44")
    assert Decimal(stats["milk_litres_today"]) == Decimal("0")
