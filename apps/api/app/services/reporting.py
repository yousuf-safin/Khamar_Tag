"""Farm-level roll-ups: the herd screen, the Money screen and the due list.

This is the one service that knows about ORM objects. It reads them and hands
plain values to growth/costing/breeding, which stay database-free. Nothing here
imports FastAPI.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal

from app.core.constants import (
    DEFAULT_REPORT_DAYS,
    VACCINE_ALERT_DAYS,
    AnimalStatus,
    BreedingState,
    ProductionKind,
)
from app.models.animal import Animal
from app.services import breeding as breeding_svc
from app.services import costing, growth

ZERO = Decimal("0")


# --------------------------------------------------------------------------
# Adapters: ORM rows -> the plain tuples the pure services take.
# --------------------------------------------------------------------------


def weight_points(animal: Animal) -> list[growth.WeightPoint]:
    return [growth.WeightPoint(w.recorded_on, w.weight_kg) for w in animal.weights]


def feed_charges(animal: Animal) -> list[costing.FeedCharge]:
    return [costing.FeedCharge(f.fed_on, f.cost) for f in animal.feed_entries]


def med_charges(animal: Animal) -> list[costing.MedCharge]:
    return [costing.MedCharge(h.occurred_on, h.cost or ZERO) for h in animal.health_records]


def production_records(animal: Animal) -> list[costing.ProductionRecord]:
    return [
        costing.ProductionRecord(p.recorded_on, p.quantity, p.unit_price) for p in animal.production
    ]


def _as_utc(value: datetime | None) -> datetime:
    """SQLite hands back naive datetimes; a freshly created row is aware.

    Normalising here keeps `current_breeding` from comparing the two.
    """
    if value is None:
        return datetime.min.replace(tzinfo=UTC)
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def current_breeding(animal: Animal):
    """The newest breeding row is the current state; older rows are history."""
    if not animal.breeding_records:
        return None
    return max(animal.breeding_records, key=lambda b: (_as_utc(b.created_at), str(b.id)))


# --------------------------------------------------------------------------
# Per-animal summary
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class AnimalSummary:
    animal_id: str
    tag: str
    name: str
    species: str  # species code, e.g. "cow"
    head_count: int
    growth: growth.GrowthSummary
    feed_per_day: Decimal
    production_per_day: Decimal
    production_kind: ProductionKind | None
    breeding_state: BreedingState | None
    pnl: costing.AnimalPnL
    cost_per_kg_gain: Decimal | None


def summarise_animal(animal: Animal, today: date, days: int = DEFAULT_REPORT_DAYS) -> AnimalSummary:
    points = weight_points(animal)
    feed = feed_charges(animal)
    meds = med_charges(animal)
    prod = production_records(animal)
    current = current_breeding(animal)

    return AnimalSummary(
        animal_id=str(animal.id),
        tag=animal.tag,
        name=animal.name,
        species=animal.species.code,
        head_count=animal.head_count,
        growth=growth.summarise(
            animal.species.normal_gain_low, animal.species.normal_gain_high, points, today
        ),
        feed_per_day=costing.feed_cost_per_day(feed, today),
        production_per_day=costing.production_per_day(prod, today),
        production_kind=animal.species.production_kind if prod else None,
        breeding_state=current.state if current else None,
        pnl=costing.animal_pnl(feed=feed, medicine=meds, production=prod, today=today, days=days),
        cost_per_kg_gain=costing.cost_per_kg_gain(points, feed, animal.head_count),
    )


# --------------------------------------------------------------------------
# Farm summary — the Money screen
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class FarmSummary:
    days: int
    animal_count: int
    feed_cost: Decimal
    medicine_cost: Decimal
    income: Decimal
    net: Decimal
    milk_litres: Decimal
    egg_count: Decimal
    feed_share_percent: int
    per_animal: list[AnimalSummary] = field(default_factory=list)


def farm_summary(
    animals: list[Animal], today: date, days: int = DEFAULT_REPORT_DAYS
) -> FarmSummary:
    live = [a for a in animals if a.status == AnimalStatus.ACTIVE]
    summaries = [summarise_animal(a, today, days) for a in live]

    feed = costing.money(sum((s.pnl.feed_cost for s in summaries), ZERO))
    meds = costing.money(sum((s.pnl.medicine_cost for s in summaries), ZERO))
    income = costing.money(sum((s.pnl.income for s in summaries), ZERO))

    milk = ZERO
    eggs = ZERO
    for animal in live:
        for entry in animal.production:
            if not (today - entry.recorded_on).days <= days or entry.recorded_on > today:
                continue
            if entry.kind == ProductionKind.MILK:
                milk += entry.quantity
            else:
                eggs += entry.quantity

    spend = feed + meds
    share = int((feed / spend * 100).to_integral_value()) if spend > ZERO else 0

    return FarmSummary(
        days=days,
        animal_count=len(live),
        feed_cost=feed,
        medicine_cost=meds,
        income=income,
        net=costing.money(income - feed - meds),
        milk_litres=milk,
        egg_count=eggs,
        feed_share_percent=share,
        per_animal=summaries,
    )


# --------------------------------------------------------------------------
# Alerts — the list at the top of the herd screen
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Alert:
    animal_id: str
    tag: str
    name: str
    kind: str  # vaccine | delivery | weigh_in | growth
    message: str
    due_on: date | None
    overdue: bool


def alerts_for(animal: Animal, today: date) -> list[Alert]:
    out: list[Alert] = []

    def add(kind: str, message: str, due_on: date | None, overdue: bool) -> None:
        out.append(
            Alert(
                animal_id=str(animal.id),
                tag=animal.tag,
                name=animal.name,
                kind=kind,
                message=message,
                due_on=due_on,
                overdue=overdue,
            )
        )

    # Vaccines and boosters: 10 days out, and anything already missed.
    for record in animal.health_records:
        due = record.next_due_on
        if due is None:
            continue
        remaining = (due - today).days
        if remaining <= VACCINE_ALERT_DAYS:
            verb = "was due" if remaining < 0 else "due"
            add("vaccine", f"{record.title} {verb} {due.isoformat()}", due, remaining < 0)

    # Delivery: 45 days out.
    current = current_breeding(animal)
    if current and breeding_svc.is_delivery_alert(
        animal.species.gestation_days, current.state, current.mated_on, today
    ):
        due = breeding_svc.expected_delivery(animal.species.gestation_days, current.mated_on)
        remaining = (due - today).days if due else 0
        add(
            "delivery",
            f"expected to deliver {due.isoformat()} ({remaining} days)"
            if remaining >= 0
            else f"was expected to deliver {due.isoformat()}",
            due,
            remaining < 0,
        )

    # No weigh-in for 35 days.
    points = weight_points(animal)
    if growth.needs_weighing(points, today):
        last = max((p.on for p in points), default=None)
        add(
            "weigh_in",
            f"not weighed since {last.isoformat()}" if last else "never weighed",
            last,
            True,
        )

    # Gaining under the species floor.
    summary = growth.summarise(
        animal.species.normal_gain_low, animal.species.normal_gain_high, points, today
    )
    if summary.below_normal:
        add("growth", "gaining below the normal range", None, False)

    return out


def farm_alerts(animals: list[Animal], today: date) -> list[Alert]:
    out: list[Alert] = []
    for animal in animals:
        if animal.status != AnimalStatus.ACTIVE:
            continue
        out.extend(alerts_for(animal, today))
    # Overdue first, then soonest.
    return sorted(out, key=lambda a: (not a.overdue, a.due_on or date.max))
