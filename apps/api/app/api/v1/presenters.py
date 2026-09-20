"""ORM rows -> response models.

Kept in one file so there is a single place to check what leaves the server,
and in particular so the public shape is next to the private one and the
difference is visible at a glance.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from app.core.config import settings
from app.core.constants import AnimalStatus, ListingStatus, ProductionKind
from app.models.animal import Animal
from app.models.farm import Farm
from app.models.listing import Listing
from app.schemas.animal import AnimalDetail, AnimalOut, BreedingOut, GrowthOut, OffspringOut, PnLOut
from app.schemas.public import (
    PublicAnimal,
    PublicHealthRecord,
    PublicSeller,
    PublicWeightPoint,
)
from app.schemas.reports import AlertOut, AnimalLine
from app.services import breeding as breeding_svc
from app.services import costing, growth, qr, reporting


def age_days(animal: Animal, today: date) -> int | None:
    if animal.date_of_birth is None:
        return None
    return max((today - animal.date_of_birth).days, 0)


def active_listing(animal: Animal) -> Listing | None:
    for listing in animal.listings:
        if listing.status == ListingStatus.ACTIVE:
            return listing
    return None


def photo_months(animal: Animal) -> list[str]:
    return sorted({p.month_key for p in animal.photos})


def _public_url(animal: Animal) -> str:
    return qr.public_url(animal.tag, settings.public_base_url)


def animal_out(animal: Animal, today: date, *, can_view_finance: bool = True) -> AnimalOut:
    summary = reporting.summarise_animal(animal, today)
    listing = active_listing(animal)
    return AnimalOut(
        id=animal.id,
        created_at=animal.created_at,
        updated_at=animal.updated_at,
        farm_id=animal.farm_id,
        tag=animal.tag,
        name=animal.name,
        species=animal.species.code,
        breed=animal.breed,
        sex=animal.sex,
        date_of_birth=animal.date_of_birth,
        age_days=age_days(animal, today),
        head_count=animal.head_count,
        purchase_date=animal.purchase_date,
        purchase_price=animal.purchase_price if can_view_finance else None,
        status=animal.status,
        mother_id=animal.mother_id,
        latest_weight_kg=summary.growth.latest_kg,
        latest_weight_on=summary.growth.latest_on,
        adg=summary.growth.adg,
        below_normal=summary.growth.below_normal,
        feed_cost_per_day=summary.feed_per_day if can_view_finance else None,
        production_per_day=summary.production_per_day,
        production_kind=summary.production_kind,
        breeding_state=summary.breeding_state,
        for_sale=listing is not None,
        asking_price=listing.asking_price if listing else None,
        photo_months=photo_months(animal),
        public_url=_public_url(animal),
    )


def breeding_out(animal: Animal, today: date) -> BreedingOut | None:
    record = reporting.current_breeding(animal)
    if record is None:
        return None
    st = breeding_svc.status(
        gestation_days=animal.species.gestation_days,
        state=record.state,
        mated_on=record.mated_on,
        delivered_on=record.delivered_on,
        offspring_count=record.offspring_count,
        today=today,
    )
    lay = None
    if animal.species.production_kind is ProductionKind.EGG:
        per_day = costing.production_per_day(reporting.production_records(animal), today)
        lay = breeding_svc.lay_rate(per_day, animal.head_count)
    return BreedingOut(
        id=record.id,
        state=st.state,
        mated_on=st.mated_on,
        expected_delivery_on=st.expected_delivery_on,
        delivered_on=st.delivered_on,
        days_to_delivery=st.days_to_delivery,
        delivery_alert=st.delivery_alert,
        offspring_count=st.offspring_count,
        lay_rate_percent=lay,
    )


def animal_detail(
    animal: Animal, today: date, offspring: list[Animal], *, can_view_finance: bool = True
) -> AnimalDetail:
    base = animal_out(animal, today, can_view_finance=can_view_finance)
    summary = reporting.summarise_animal(animal, today)

    # The whole profit tab: skipped, not just hidden, for a member without
    # finance.view — see AnimalDetail in schemas/animal.py.
    pnl = None
    cost_per_kg_gain = None
    lifetime_cost = lifetime_feed_cost = lifetime_medicine_cost = None
    lifetime_days = None
    cost_per_kg_live = None
    profit_at_asking_price = None

    if can_view_finance:
        lifetime = costing.lifetime_cost(
            purchase_price=animal.purchase_price,
            purchase_date=animal.purchase_date,
            feed=reporting.feed_charges(animal),
            medicine=reporting.med_charges(animal),
            points=reporting.weight_points(animal),
            today=today,
            head_count=animal.head_count,
        )
        listing = active_listing(animal)
        pnl = PnLOut(**summary.pnl.__dict__)
        cost_per_kg_gain = summary.cost_per_kg_gain
        lifetime_cost = lifetime.total
        lifetime_feed_cost = lifetime.feed_cost
        lifetime_medicine_cost = lifetime.medicine_cost
        lifetime_days = lifetime.days_held
        cost_per_kg_live = lifetime.cost_per_kg_live
        profit_at_asking_price = (
            costing.profit_at_price(listing.asking_price, lifetime) if listing else None
        )

    return AnimalDetail(
        **base.model_dump(),
        growth=GrowthOut(**summary.growth.__dict__),
        pnl=pnl,
        cost_per_kg_gain=cost_per_kg_gain,
        lifetime_cost=lifetime_cost,
        lifetime_feed_cost=lifetime_feed_cost,
        lifetime_medicine_cost=lifetime_medicine_cost,
        lifetime_days=lifetime_days,
        cost_per_kg_live=cost_per_kg_live,
        profit_at_asking_price=profit_at_asking_price,
        breeding=breeding_out(animal, today),
        offspring=[
            OffspringOut(id=o.id, tag=o.tag, name=o.name, date_of_birth=o.date_of_birth)
            for o in offspring
        ],
    )


def animal_line(summary: reporting.AnimalSummary) -> AnimalLine:
    return AnimalLine(
        animal_id=summary.animal_id,
        tag=summary.tag,
        name=summary.name,
        species=summary.species,
        feed_cost=summary.pnl.feed_cost,
        medicine_cost=summary.pnl.medicine_cost,
        income=summary.pnl.income,
        net=summary.pnl.net,
        is_fattening=summary.pnl.is_fattening,
        production_per_day=summary.production_per_day,
        production_kind=summary.production_kind,
    )


def alert_out(alert: reporting.Alert) -> AlertOut:
    return AlertOut(
        animal_id=alert.animal_id,
        tag=alert.tag,
        name=alert.name,
        kind=alert.kind,
        message=alert.message,
        due_on=alert.due_on,
        overdue=alert.overdue,
    )


# --------------------------------------------------------------------------
# Public. Rule 5 lives here: no purchase price, no feed or medicine cost,
# no margin, no contact record. The schema has nowhere to put them.
# --------------------------------------------------------------------------


def public_animal(
    animal: Animal,
    farm: Farm,
    today: date,
    *,
    animals_on_record: int,
    photo_urls: list[str],
) -> PublicAnimal:
    points = reporting.weight_points(animal)
    summary = growth.summarise(
        animal.species.normal_gain_low, animal.species.normal_gain_high, points, today
    )
    per_day = costing.production_per_day(reporting.production_records(animal), today)
    record = reporting.current_breeding(animal)
    listing = active_listing(animal)

    return PublicAnimal(
        tag=animal.tag,
        name=animal.name,
        species=animal.species.code,
        species_icon=animal.species.icon,
        animal_group=animal.species.animal_group,
        normal_gain_low=animal.species.normal_gain_low,
        normal_gain_high=animal.species.normal_gain_high,
        breed=animal.breed,
        sex=animal.sex,
        date_of_birth=animal.date_of_birth,
        age_days=age_days(animal, today),
        head_count=animal.head_count,
        latest_weight_kg=summary.latest_kg,
        latest_weight_on=summary.latest_on,
        weigh_in_count=summary.weigh_in_count,
        weight_history=[
            PublicWeightPoint(recorded_on=p.on, weight_kg=p.kg) for p in growth.sort_points(points)
        ],
        photo_months=photo_months(animal),
        photo_urls=photo_urls,
        vaccinations=[
            PublicHealthRecord(occurred_on=h.occurred_on, kind=str(h.kind), title=h.title)
            for h in sorted(animal.health_records, key=lambda h: h.occurred_on, reverse=True)
        ],
        production_per_day=per_day if per_day > Decimal("0") else None,
        production_kind=animal.species.production_kind if per_day else None,
        offspring_count=record.offspring_count if record else 0,
        expected_delivery_on=(
            breeding_svc.expected_delivery(animal.species.gestation_days, record.mated_on)
            if record
            else None
        ),
        for_sale=listing is not None,
        asking_price=listing.asking_price if listing else None,
        seller=PublicSeller(
            name=farm.owner.name,
            district=farm.district or farm.owner.district,
            animals_on_record=animals_on_record,
            keeping_records_since=farm.created_at.date() if farm.created_at else None,
        ),
        public_url=_public_url(animal),
    )


__all__ = [
    "AnimalStatus",
    "active_listing",
    "age_days",
    "alert_out",
    "animal_detail",
    "animal_line",
    "animal_out",
    "breeding_out",
    "photo_months",
    "public_animal",
]
