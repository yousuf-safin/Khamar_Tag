"""Weight gain: how fast, and is that normal for the species.

Everything here takes plain `(date, Decimal)` points rather than ORM rows, so
the rules can be tested without a database and mirrored in the web client.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import NamedTuple

from app.core.constants import NORMAL_DAILY_GAIN, STALE_WEIGHT_DAYS, Species

ZERO = Decimal("0")
GAIN_PLACES = Decimal("0.0001")


class WeightPoint(NamedTuple):
    on: date
    kg: Decimal


@dataclass(frozen=True)
class GrowthSummary:
    """What the Growth tab and the herd row both need."""

    latest_kg: Decimal | None
    latest_on: date | None
    first_kg: Decimal | None
    first_on: date | None
    total_gain_kg: Decimal
    days_on_record: int
    adg: Decimal | None
    normal_low: Decimal
    normal_high: Decimal
    below_normal: bool
    weigh_in_count: int
    days_since_weighing: int | None
    needs_weighing: bool


def normal_band(species: Species) -> tuple[Decimal, Decimal]:
    """Healthy daily gain for the species, as (low, high) kg/day."""
    return NORMAL_DAILY_GAIN[Species(species)]


def sort_points(points: list[WeightPoint]) -> list[WeightPoint]:
    return sorted(points, key=lambda p: p.on)


def average_daily_gain(points: list[WeightPoint]) -> Decimal | None:
    """(latest - previous) / days between. None with fewer than two weigh-ins.

    Two weigh-ins on the same day cannot produce a rate, so that is None too.
    """
    ordered = sort_points(points)
    if len(ordered) < 2:
        return None
    previous, latest = ordered[-2], ordered[-1]
    span = (latest.on - previous.on).days
    if span <= 0:
        return None
    return ((latest.kg - previous.kg) / Decimal(span)).quantize(GAIN_PLACES)


def is_below_normal(species: Species, adg: Decimal | None) -> bool:
    """Only a real, measured rate can be below normal — an unknown one is not a flag."""
    if adg is None:
        return False
    return adg < normal_band(species)[0]


def total_gain(points: list[WeightPoint]) -> Decimal:
    ordered = sort_points(points)
    if len(ordered) < 2:
        return ZERO
    return ordered[-1].kg - ordered[0].kg


def weighed_span_days(points: list[WeightPoint]) -> int:
    ordered = sort_points(points)
    if len(ordered) < 2:
        return 0
    return (ordered[-1].on - ordered[0].on).days


def days_since_weighing(points: list[WeightPoint], today: date) -> int | None:
    ordered = sort_points(points)
    if not ordered:
        return None
    return (today - ordered[-1].on).days


def needs_weighing(points: list[WeightPoint], today: date) -> bool:
    """Fires after 35 days with no weight entry — and for an animal never weighed."""
    gap = days_since_weighing(points, today)
    if gap is None:
        return True
    return gap > STALE_WEIGHT_DAYS


def band_projection(
    species: Species, points: list[WeightPoint], today: date | None = None
) -> tuple[Decimal, Decimal] | None:
    """Where a normal animal would be now, starting from the first weigh-in.

    This is the shaded band behind the line on the Growth chart.
    """
    ordered = sort_points(points)
    if not ordered:
        return None
    start = ordered[0]
    end_on = today or ordered[-1].on
    span = Decimal(max((end_on - start.on).days, 0))
    low, high = normal_band(species)
    return (start.kg + low * span, start.kg + high * span)


def summarise(
    species: Species, points: list[WeightPoint], today: date | None = None
) -> GrowthSummary:
    day = today or date.today()
    ordered = sort_points(points)
    low, high = normal_band(species)
    adg = average_daily_gain(ordered)
    gap = days_since_weighing(ordered, day)
    return GrowthSummary(
        latest_kg=ordered[-1].kg if ordered else None,
        latest_on=ordered[-1].on if ordered else None,
        first_kg=ordered[0].kg if ordered else None,
        first_on=ordered[0].on if ordered else None,
        total_gain_kg=total_gain(ordered),
        days_on_record=weighed_span_days(ordered),
        adg=adg,
        normal_low=low,
        normal_high=high,
        below_normal=is_below_normal(species, adg),
        weigh_in_count=len(ordered),
        days_since_weighing=gap,
        needs_weighing=needs_weighing(ordered, day),
    )
