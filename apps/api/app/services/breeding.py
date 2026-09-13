"""Delivery dates and the states a female moves between.

Poultry does not have a gestation period, so `hen` is deliberately absent from
GESTATION_DAYS and every function here returns None for it rather than
pretending. A laying flock uses `laying` + head_count instead.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from app.core.constants import (
    GESTATION_DAYS,
    PREGNANCY_ALERT_DAYS,
    BreedingState,
    Sex,
    Species,
)

ZERO = Decimal("0")


@dataclass(frozen=True)
class BreedingStatus:
    state: BreedingState
    mated_on: date | None
    expected_delivery_on: date | None
    delivered_on: date | None
    days_to_delivery: int | None
    delivery_alert: bool
    offspring_count: int


def gestation_days(species: Species) -> int | None:
    return GESTATION_DAYS.get(Species(species))


def expected_delivery(species: Species, mated_on: date | None) -> date | None:
    """mated_on + gestation days. None for poultry, or when no mating is recorded."""
    if mated_on is None:
        return None
    days = gestation_days(species)
    if days is None:
        return None
    return mated_on + timedelta(days=days)


def days_to_delivery(species: Species, mated_on: date | None, today: date) -> int | None:
    due = expected_delivery(species, mated_on)
    if due is None:
        return None
    return (due - today).days


def is_delivery_alert(
    species: Species, state: BreedingState, mated_on: date | None, today: date
) -> bool:
    """Fires inside the 45-day window, and stays on once she is overdue."""
    if BreedingState(state) is not BreedingState.PREGNANT:
        return False
    remaining = days_to_delivery(species, mated_on, today)
    if remaining is None:
        return False
    return remaining <= PREGNANCY_ALERT_DAYS


def default_state(species: Species, sex: Sex) -> BreedingState | None:
    """What a newly added animal starts as. Males have no breeding record."""
    if Sex(sex) is not Sex.FEMALE:
        return None
    return BreedingState.LAYING if Species(species) is Species.HEN else BreedingState.DRY


def next_state(
    *,
    species: Species,
    current: BreedingState,
    mated_on: date | None = None,
    delivered_on: date | None = None,
) -> BreedingState:
    """The lactation state machine.

    dry --mated--> pregnant --delivered--> lactating --mated--> pregnant

    A cow is routinely mated again while still in milk, so a mating date on a
    lactating animal moves her back to pregnant rather than being rejected.
    Poultry stays `laying` throughout; nothing moves it.
    """
    current = BreedingState(current)
    if Species(species) is Species.HEN:
        return BreedingState.LAYING
    if delivered_on is not None:
        return BreedingState.LACTATING
    if mated_on is not None:
        return BreedingState.PREGNANT
    return current


def status(
    *,
    species: Species,
    state: BreedingState,
    mated_on: date | None,
    delivered_on: date | None,
    offspring_count: int,
    today: date,
) -> BreedingStatus:
    due = expected_delivery(species, mated_on)
    return BreedingStatus(
        state=BreedingState(state),
        mated_on=mated_on,
        expected_delivery_on=due,
        delivered_on=delivered_on,
        days_to_delivery=(due - today).days if due else None,
        delivery_alert=is_delivery_alert(species, state, mated_on, today),
        offspring_count=offspring_count,
    )


def lay_rate(eggs_per_day: Decimal, head_count: int) -> Decimal | None:
    """Eggs per bird per day, as a percentage. Rule 6."""
    if head_count <= 0:
        return None
    return (Decimal(eggs_per_day) / Decimal(head_count) * Decimal(100)).quantize(Decimal("0.1"))
