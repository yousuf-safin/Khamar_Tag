"""GET /species and GET /species/{id}/breeds: the catalogue every signed-in
user reads, regardless of which farm (or whether they're a member of one)."""

from __future__ import annotations

from httpx import AsyncClient


async def test_species_requires_sign_in(client: AsyncClient):
    assert (await client.get("/species")).status_code == 401


async def test_species_lists_all_eleven_seeded_species_in_sort_order(auth: AsyncClient):
    res = await auth.get("/species")
    assert res.status_code == 200
    rows = res.json()
    assert len(rows) == 11
    assert [r["sort_order"] for r in rows] == sorted(r["sort_order"] for r in rows)
    codes = {r["code"] for r in rows}
    assert codes == {
        "cow",
        "buffalo",
        "goat",
        "sheep",
        "hen",
        "duck",
        "pigeon",
        "quail",
        "turkey",
        "goose",
        "rabbit",
    }


async def test_a_species_row_carries_gestation_and_gain_band(auth: AsyncClient):
    res = await auth.get("/species")
    rows = res.json()
    cow = next(r for r in rows if r["code"] == "cow")
    assert cow["animal_group"] == "cattle"
    assert cow["gestation_days"] == 283
    assert cow["normal_gain_low"] == "0.450"
    assert cow["normal_gain_high"] == "0.750"
    assert cow["tag_prefix"] == "CW"
    assert cow["production_kind"] == "milk"

    hen = next(r for r in rows if r["code"] == "hen")
    assert hen["animal_group"] == "poultry"
    assert hen["gestation_days"] is None
    assert hen["production_kind"] == "egg"


async def test_breeds_lists_only_that_species_active_breeds(auth: AsyncClient):
    species = (await auth.get("/species")).json()
    cow = next(r for r in species if r["code"] == "cow")
    goat = next(r for r in species if r["code"] == "goat")

    cow_breeds = (await auth.get(f"/species/{cow['id']}/breeds")).json()
    names = {b["name_en"] for b in cow_breeds}
    assert names == {"Sahiwal", "Red Chittagong", "Pabna", "Local cross", "Holstein cross"}

    goat_breeds = (await auth.get(f"/species/{goat['id']}/breeds")).json()
    assert {b["name_en"] for b in goat_breeds} == {"Black Bengal", "Jamnapari"}


async def test_a_species_with_no_seeded_breeds_returns_an_empty_list(auth: AsyncClient):
    species = (await auth.get("/species")).json()
    buffalo = next(r for r in species if r["code"] == "buffalo")
    res = await auth.get(f"/species/{buffalo['id']}/breeds")
    assert res.status_code == 200
    assert res.json() == []


async def test_an_unknown_species_id_is_404(auth: AsyncClient):
    res = await auth.get("/species/00000000-0000-0000-0000-000000000000/breeds")
    assert res.status_code == 404
