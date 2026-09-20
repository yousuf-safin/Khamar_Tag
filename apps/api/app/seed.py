"""Load the prototype's demo farm.

The six animals, their weigh-ins, feed, milk and eggs, vaccines and breeding
come straight from `docs/prototype/khamar-tag-v2.html`, which was written
against a frozen "today" of 2026-09-10. Rather than hard-code that date and
watch every alert go stale, the seed shifts the whole history so the newest
entry lands on today — the demo then always shows a farm that was updated
this morning, which is the point of it.

The prototype only listed the last two or three days of feed and a week of
milk, because that was all its screens needed. A real farm feeds every day,
and with three days of feed the Money screen understates a month by a factor
of ten and cost-per-kg-of-gain has no feed inside the weighed period at all.
So the seed repeats each animal's daily pattern back across the reporting
window — the same rations, the same prices, just every day rather than three.

Run with:  python -m app.seed        (add --reset to wipe the farm first)
"""

from __future__ import annotations

import asyncio
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import delete, select

from app.core.constants import (
    DEFAULT_EGG_PRICE,
    DEFAULT_FEED_CATALOGUE,
    DEFAULT_MILK_PRICE,
    AnimalStatus,
    BreedingState,
    FarmRole,
    HealthKind,
    MemberStatus,
    ProductionKind,
    Sex,
)
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.animal import Animal
from app.models.breeding import BreedingRecord
from app.models.farm import Farm
from app.models.farm_member import FarmMember
from app.models.feed import FeedEntry, FeedItem, FeedPriceHistory
from app.models.health import HealthRecord
from app.models.listing import Listing
from app.models.photo import Photo
from app.models.production import ProductionEntry
from app.models.species import Species
from app.models.user import User
from app.models.weight import WeightEntry
from app.services import breeding as breeding_svc
from app.services.tagging import suggest_tag_prefix

# The prototype's frozen "today".
PROTOTYPE_TODAY = date(2026, 9, 10)

# How far back to repeat the daily feed and production pattern.
HISTORY_DAYS = 120

DEMO_PHONE = "01712345678"
DEMO_PASSWORD = "khamar123"
DEMO_NAME = "Rahima Khatun"
DEMO_FARM = "Trishal Khamar"
DEMO_DISTRICT = "Mymensingh"
DEMO_UPAZILA = "Trishal"


def D(v) -> Decimal:  # noqa: N802 - reads better than `dec` in a table of data
    return Decimal(str(v))


def d(iso: str) -> date:
    return date.fromisoformat(iso)


def _daily_ration(rows: list[tuple]) -> list[tuple[str, float, float]]:
    """One day's worth of feed from the prototype's multi-day list.

    The rows are (date, feed, kg, cost); the most recent date is the animal's
    normal daily ration, which is what gets repeated.
    """
    if not rows:
        return []
    newest = max(r[0] for r in rows)
    return [(name, qty, cost) for iso, name, qty, cost in rows if iso == newest]


# (name, tag, species, breed, sex, dob, head_count, purchase (date, price), asking price)
ANIMALS = [
    {
        "name": "Lalu",
        "tag": "CW-0142",
        "species": "cow",
        "breed": "Sahiwal",
        "sex": Sex.MALE,
        "dob": "2024-11-02",
        "head_count": 1,
        "purchase": ("2026-03-01", 96000),
        "asking_price": 168000,
        "weights": [
            ("2026-04-04", 238),
            ("2026-05-06", 267),
            ("2026-06-05", 291),
            ("2026-07-05", 318),
            ("2026-08-06", 347),
            ("2026-09-04", 372),
        ],
        "photos": ["2026-05", "2026-06", "2026-07", "2026-08", "2026-09"],
        "health": [
            ("2026-03-10", HealthKind.VACCINE, "FMD first dose", None, 450, "2026-09-10"),
            ("2026-05-02", HealthKind.DEWORMING, "Albendazole", None, 180, None),
        ],
        "feed": [
            ("2026-09-09", "Rice bran", 3, 114),
            ("2026-09-09", "Napier grass", 12, 60),
            ("2026-09-09", "Mustard cake", 1.5, 87),
            ("2026-09-08", "Rice bran", 3, 114),
            ("2026-09-08", "Napier grass", 12, 60),
            ("2026-09-07", "Rice bran", 3, 114),
            ("2026-09-07", "Napier grass", 12, 60),
        ],
        "production": [],
        "breeding": None,
    },
    {
        "name": "Kali",
        "tag": "CW-0143",
        "species": "cow",
        "breed": "Local cross",
        "sex": Sex.FEMALE,
        "dob": "2023-02-14",
        "head_count": 1,
        "purchase": ("2026-02-20", 112000),
        "asking_price": None,
        "weights": [
            ("2026-05-06", 286),
            ("2026-06-05", 291),
            ("2026-07-05", 295),
            ("2026-08-06", 297),
            ("2026-09-04", 299),
        ],
        "photos": ["2026-05", "2026-06", "2026-08", "2026-09"],
        "health": [
            ("2026-04-11", HealthKind.VACCINE, "Anthrax", None, 400, "2027-04-11"),
            ("2026-08-20", HealthKind.TREATMENT, "Mild fever, antibiotic", None, 850, None),
        ],
        "feed": [
            ("2026-09-09", "Rice bran", 4, 152),
            ("2026-09-09", "Napier grass", 14, 70),
            ("2026-09-09", "Mustard cake", 2, 116),
            ("2026-09-08", "Rice bran", 4, 152),
            ("2026-09-08", "Napier grass", 14, 70),
            ("2026-09-08", "Mustard cake", 2, 116),
        ],
        "production": [
            ("2026-09-09", 8.5),
            ("2026-09-08", 9),
            ("2026-09-07", 8.5),
            ("2026-09-06", 9.5),
            ("2026-09-05", 9),
            ("2026-09-04", 8.5),
            ("2026-09-03", 9),
        ],
        "breeding": {
            "state": BreedingState.LACTATING,
            "mated_on": "2026-06-22",
            "delivered_on": "2026-04-02",
            "offspring_count": 1,
        },
        # Born on the farm, so it gets its own record with the mother linked.
        "calf": {"name": "Moti", "tag": "CW-0151", "dob": "2026-04-02", "weight": 96},
    },
    {
        "name": "Shanti",
        "tag": "CW-0148",
        "species": "cow",
        "breed": "Sahiwal",
        "sex": Sex.FEMALE,
        "dob": "2023-08-10",
        "head_count": 1,
        "purchase": ("2026-01-15", 134000),
        "asking_price": None,
        "weights": [
            ("2026-05-06", 312),
            ("2026-06-05", 324),
            ("2026-07-05", 336),
            ("2026-08-06", 349),
            ("2026-09-04", 361),
        ],
        "photos": ["2026-06", "2026-07", "2026-09"],
        "health": [
            ("2026-06-02", HealthKind.CHECKUP, "Pregnancy confirmed", None, 600, None),
            ("2026-08-14", HealthKind.VACCINE, "FMD booster", None, 450, "2027-02-14"),
        ],
        "feed": [
            ("2026-09-09", "Rice bran", 4, 152),
            ("2026-09-09", "Napier grass", 15, 75),
            ("2026-09-09", "Mustard cake", 2, 116),
            ("2026-09-08", "Rice bran", 4, 152),
            ("2026-09-08", "Napier grass", 15, 75),
        ],
        "production": [],
        "breeding": {
            "state": BreedingState.PREGNANT,
            "mated_on": "2026-04-18",
            "delivered_on": None,
            "offspring_count": 0,
        },
    },
    {
        "name": "Chotu",
        "tag": "GT-0027",
        "species": "goat",
        "breed": "Black Bengal",
        "sex": Sex.MALE,
        "dob": "2026-01-08",
        "head_count": 1,
        "purchase": None,
        "asking_price": 19500,
        "weights": [
            ("2026-05-06", 12.1),
            ("2026-06-05", 14.8),
            ("2026-07-05", 17.4),
            ("2026-08-06", 20.2),
            ("2026-09-04", 22.9),
        ],
        "photos": ["2026-06", "2026-07", "2026-08", "2026-09"],
        "health": [
            ("2026-03-22", HealthKind.VACCINE, "PPR", None, 120, "2027-03-22"),
            ("2026-06-14", HealthKind.DEWORMING, "Ivermectin", None, 90, None),
        ],
        "feed": [
            ("2026-09-09", "Napier grass", 3, 15),
            ("2026-09-09", "Wheat bran", 0.5, 22),
            ("2026-09-08", "Napier grass", 3, 15),
            ("2026-09-08", "Wheat bran", 0.5, 22),
        ],
        "production": [],
        "breeding": None,
    },
    {
        "name": "Rani",
        "tag": "GT-0028",
        "species": "goat",
        "breed": "Jamnapari",
        "sex": Sex.FEMALE,
        "dob": "2025-09-30",
        "head_count": 1,
        "purchase": ("2026-02-05", 14000),
        "asking_price": None,
        "weights": [
            ("2026-05-06", 18.5),
            ("2026-06-05", 21),
            ("2026-07-05", 23.2),
            ("2026-08-06", 25.6),
            ("2026-09-04", 27.4),
        ],
        "photos": ["2026-06", "2026-07", "2026-09"],
        "health": [("2026-05-15", HealthKind.VACCINE, "PPR", None, 120, "2026-09-15")],
        "feed": [
            ("2026-09-09", "Napier grass", 3.5, 18),
            ("2026-09-09", "Wheat bran", 0.6, 26),
            ("2026-09-08", "Napier grass", 3.5, 18),
        ],
        "production": [("2026-09-09", 0.8), ("2026-09-08", 0.9), ("2026-09-07", 0.8)],
        "breeding": {
            "state": BreedingState.PREGNANT,
            "mated_on": "2026-06-05",
            "delivered_on": None,
            "offspring_count": 1,
        },
        "calf": {"name": "Kalo", "tag": "GT-0031", "dob": "2026-02-19", "weight": 9.4},
    },
    {
        "name": "Shed 2 flock",
        "tag": "HN-0310",
        "species": "hen",
        "breed": "Sonali",
        "sex": Sex.FEMALE,
        "dob": "2026-03-12",
        "head_count": 60,
        "purchase": ("2026-03-12", 9600),
        "asking_price": None,
        "weights": [
            ("2026-06-05", 1.25),
            ("2026-07-05", 1.52),
            ("2026-08-06", 1.68),
            ("2026-09-04", 1.78),
        ],
        "photos": ["2026-07", "2026-08", "2026-09"],
        "health": [
            ("2026-06-20", HealthKind.VACCINE, "Newcastle ND-Lasota", None, 900, None),
            ("2026-08-02", HealthKind.VACCINE, "Fowl pox", None, 700, "2026-09-12"),
        ],
        "feed": [
            ("2026-09-09", "Layer feed", 6.5, 403),
            ("2026-09-08", "Layer feed", 6.5, 403),
            ("2026-09-07", "Layer feed", 6.4, 397),
        ],
        "production": [
            ("2026-09-09", 44),
            ("2026-09-08", 46),
            ("2026-09-07", 41),
            ("2026-09-06", 45),
            ("2026-09-05", 43),
            ("2026-09-04", 46),
            ("2026-09-03", 42),
        ],
        "breeding": {
            "state": BreedingState.LAYING,
            "mated_on": None,
            "delivered_on": None,
            "offspring_count": 0,
        },
    },
]


async def reset_demo_farm(session) -> None:
    """Remove the demo user and everything cascading off it."""
    user = (
        await session.execute(select(User).where(User.phone == DEMO_PHONE))
    ).scalar_one_or_none()
    if user is not None:
        await session.execute(delete(User).where(User.id == user.id))
        await session.flush()


async def seed(reset: bool = False) -> None:
    today = date.today()
    # Everything in the tables above is relative to the prototype's frozen day.
    shift = timedelta(days=(today - PROTOTYPE_TODAY).days)

    def on(iso: str | None) -> date | None:
        return d(iso) + shift if iso else None

    async with SessionLocal() as session:
        if reset:
            await reset_demo_farm(session)

        existing = (
            await session.execute(select(User).where(User.phone == DEMO_PHONE))
        ).scalar_one_or_none()
        if existing is not None:
            print(f"Demo farm already seeded ({DEMO_PHONE}). Use --reset to reload it.")
            return

        user = User(
            phone=DEMO_PHONE,
            password_hash=hash_password(DEMO_PASSWORD),
            name=DEMO_NAME,
            district=DEMO_DISTRICT,
            upazila=DEMO_UPAZILA,
        )
        farm = Farm(
            owner=user,
            name=DEMO_FARM,
            district=DEMO_DISTRICT,
            upazila=DEMO_UPAZILA,
            tag_prefix=suggest_tag_prefix(DEMO_FARM),
        )
        # The prototype's farm has been keeping records since January.
        farm.created_at = datetime.combine(on("2026-01-15"), datetime.min.time())
        farm.members.append(
            FarmMember(
                user=user,
                role=FarmRole.OWNER,
                status=MemberStatus.ACTIVE,
                joined_at=farm.created_at,
            )
        )
        session.add_all([user, farm])

        species_by_code: dict[str, Species] = {
            s.code: s for s in (await session.execute(select(Species))).scalars().all()
        }

        catalogue: dict[str, FeedItem] = {}
        for name_en, name_bn, price in DEFAULT_FEED_CATALOGUE:
            item = FeedItem(farm=farm, name_en=name_en, name_bn=name_bn, price_per_kg=price)
            item.price_history.append(
                FeedPriceHistory(price_per_kg=price, effective_from=on("2026-01-15"))
            )
            session.add(item)
            catalogue[name_en] = item

        by_tag: dict[str, Animal] = {}
        for spec in ANIMALS:
            purchase = spec["purchase"]
            species = species_by_code[spec["species"]]
            animal = Animal(
                farm=farm,
                tag=spec["tag"],
                name=spec["name"],
                species_id=species.id,
                breed=spec["breed"],
                sex=spec["sex"],
                date_of_birth=on(spec["dob"]),
                head_count=spec["head_count"],
                purchase_date=on(purchase[0]) if purchase else None,
                purchase_price=D(purchase[1]) if purchase else None,
                status=AnimalStatus.ACTIVE,
            )
            session.add(animal)
            by_tag[spec["tag"]] = animal

            for iso, kg in spec["weights"]:
                animal.weights.append(WeightEntry(recorded_on=on(iso), weight_kg=D(kg)))

            for month in spec["photos"]:
                taken = d(month + "-15") + shift
                animal.photos.append(
                    Photo(
                        taken_on=taken,
                        month_key=taken.strftime("%Y-%m"),
                        storage_path=f"demo/{spec['tag']}/{taken.strftime('%Y-%m')}.jpg",
                        is_cover=month == spec["photos"][-1],
                    )
                )

            for iso, kind, title, notes, cost, due in spec["health"]:
                animal.health_records.append(
                    HealthRecord(
                        occurred_on=on(iso),
                        kind=kind,
                        title=title,
                        notes=notes,
                        cost=D(cost),
                        next_due_on=on(due),
                    )
                )

            # The prototype's ration, repeated back day by day. `start` keeps a
            # young animal from being fed before it was born or bought.
            ration = _daily_ration(spec["feed"])
            start = max(
                filter(None, [animal.purchase_date, animal.date_of_birth, None]),
                default=None,
            )
            for offset in range(HISTORY_DAYS):
                fed_on = today - timedelta(days=offset)
                if start and fed_on < start:
                    break
                for feed_name, qty, cost in ration:
                    animal.feed_entries.append(
                        FeedEntry(
                            fed_on=fed_on,
                            feed_item=catalogue[feed_name],
                            quantity_kg=D(qty),
                            cost=D(cost),
                        )
                    )

            kind = species.production_kind or ProductionKind.MILK
            price = DEFAULT_EGG_PRICE if kind is ProductionKind.EGG else DEFAULT_MILK_PRICE
            # Same treatment for milk and eggs: the prototype's week, repeated,
            # so a month of income is a month of income.
            week = [q for _, q in spec["production"]]
            if week:
                for offset in range(HISTORY_DAYS):
                    recorded_on = today - timedelta(days=offset)
                    if start and recorded_on < start:
                        break
                    animal.production.append(
                        ProductionEntry(
                            recorded_on=recorded_on,
                            kind=kind,
                            quantity=D(week[offset % len(week)]),
                            unit_price=price,
                        )
                    )

            breeding = spec["breeding"]
            if breeding:
                mated = on(breeding["mated_on"])
                animal.breeding_records.append(
                    BreedingRecord(
                        state=breeding["state"],
                        mated_on=mated,
                        expected_delivery_on=breeding_svc.expected_delivery(
                            species.gestation_days, mated
                        ),
                        delivered_on=on(breeding["delivered_on"]),
                        offspring_count=breeding["offspring_count"],
                    )
                )

            if spec["asking_price"]:
                animal.listings.append(Listing(asking_price=D(spec["asking_price"])))

        # Calves and kids born on the farm: their own record, linked to the mother.
        for spec in ANIMALS:
            calf = spec.get("calf")
            if not calf:
                continue
            mother = by_tag[spec["tag"]]
            young = Animal(
                farm=farm,
                tag=calf["tag"],
                name=calf["name"],
                species_id=species_by_code[spec["species"]].id,
                breed=spec["breed"],
                sex=Sex.FEMALE,
                date_of_birth=on(calf["dob"]),
                head_count=1,
                status=AnimalStatus.ACTIVE,
                mother=mother,
            )
            young.weights.append(
                WeightEntry(recorded_on=on("2026-09-04"), weight_kg=D(calf["weight"]))
            )
            session.add(young)

        await session.commit()

    print(
        f"Seeded {len(ANIMALS) + 2} animals for {DEMO_NAME} — "
        f"log in as {DEMO_PHONE} / {DEMO_PASSWORD}"
    )


def main() -> None:
    asyncio.run(seed(reset="--reset" in sys.argv))


if __name__ == "__main__":
    main()
