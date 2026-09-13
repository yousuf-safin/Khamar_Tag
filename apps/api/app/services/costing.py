"""Money per animal. The only numbers in the product that change decisions.

Three separate questions live here and they are deliberately not the same one:

* **Cost per kg of gain** — is fattening this animal still worth the feed?
* **30-day P&L** — is a milking or laying animal paying for herself right now?
* **Lifetime cost** — what is the lowest sale price that does not lose money?

A fattening animal is negative every month by design; it pays back once, at
sale. Rule 4 in the brief: do not call that a loss in the UI.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import NamedTuple

from app.core.constants import DEFAULT_REPORT_DAYS
from app.services.growth import WeightPoint, sort_points, total_gain

ZERO = Decimal("0")
TAKA = Decimal("0.01")


class FeedCharge(NamedTuple):
    on: date
    cost: Decimal


class MedCharge(NamedTuple):
    on: date
    cost: Decimal


class ProductionRecord(NamedTuple):
    on: date
    quantity: Decimal
    unit_price: Decimal


@dataclass(frozen=True)
class AnimalPnL:
    """One animal over a window, usually 30 days."""

    days: int
    feed_cost: Decimal
    medicine_cost: Decimal
    income: Decimal
    net: Decimal
    is_fattening: bool


@dataclass(frozen=True)
class LifetimeCost:
    purchase_price: Decimal
    feed_cost: Decimal
    medicine_cost: Decimal
    total: Decimal
    days_held: int
    cost_per_kg_live: Decimal | None


def money(value: Decimal) -> Decimal:
    return Decimal(value).quantize(TAKA, rounding=ROUND_HALF_UP)


def _window_start(today: date, days: int) -> date:
    return today - timedelta(days=days)


def _within(rows, today: date, days: int):
    start = _window_start(today, days)
    return [r for r in rows if start <= r.on <= today]


def feed_cost(charges: list[FeedCharge], today: date, days: int = DEFAULT_REPORT_DAYS) -> Decimal:
    """What was actually spent on feed in the window. Snapshot costs, never recomputed."""
    return money(sum((c.cost for c in _within(charges, today, days)), ZERO))


def feed_cost_per_day(charges: list[FeedCharge], today: date, days: int = 7) -> Decimal:
    """Typical daily feed spend, averaged over the days that were actually logged.

    Dividing by the window length instead would punish a farmer for missing a
    day, and the herd screen shows this number every morning.
    """
    recent = _within(charges, today, days)
    if not recent:
        return ZERO
    logged_days = len({c.on for c in recent})
    return money(sum((c.cost for c in recent), ZERO) / Decimal(logged_days))


def medicine_cost(
    charges: list[MedCharge], today: date, days: int = DEFAULT_REPORT_DAYS
) -> Decimal:
    return money(sum((c.cost for c in _within(charges, today, days) if c.cost), ZERO))


def production_income(
    records: list[ProductionRecord], today: date, days: int = DEFAULT_REPORT_DAYS
) -> Decimal:
    """Value of what was collected in the window, at the price snapshotted per entry."""
    return money(sum((r.quantity * r.unit_price for r in _within(records, today, days)), ZERO))


def production_per_day(records: list[ProductionRecord], today: date, days: int = 7) -> Decimal:
    """Litres or eggs a day, averaged over logged days — same reasoning as feed."""
    recent = _within(records, today, days)
    if not recent:
        return ZERO
    logged_days = len({r.on for r in recent})
    return (sum((r.quantity for r in recent), ZERO) / Decimal(logged_days)).quantize(
        Decimal("0.001")
    )


def cost_per_kg_gain(
    points: list[WeightPoint], charges: list[FeedCharge], head_count: int = 1
) -> Decimal | None:
    """Feed spent across the weighed period, divided by the kg put on in it.

    `head_count` matters for a flock: a weigh-in records the weight of one
    bird, but the feed bill is for all sixty of them. Without the multiplier
    the answer is out by that factor.

    Returns None rather than dividing by zero when the animal did not gain —
    which is itself the answer worth showing.
    """
    ordered = sort_points(points)
    if len(ordered) < 2:
        return None
    gain = total_gain(ordered) * Decimal(max(head_count, 1))
    if gain <= ZERO:
        return None
    first, last = ordered[0].on, ordered[-1].on
    spent = sum((c.cost for c in charges if first <= c.on <= last), ZERO)
    if spent <= ZERO:
        return None
    return money(spent / gain)


def animal_pnl(
    *,
    feed: list[FeedCharge],
    medicine: list[MedCharge],
    production: list[ProductionRecord],
    today: date,
    days: int = DEFAULT_REPORT_DAYS,
) -> AnimalPnL:
    f = feed_cost(feed, today, days)
    m = medicine_cost(medicine, today, days)
    i = production_income(production, today, days)
    return AnimalPnL(
        days=days,
        feed_cost=f,
        medicine_cost=m,
        income=i,
        net=money(i - f - m),
        # No milk, no eggs: this animal is being grown for meat, so a negative
        # month is the expected shape and the UI labels it "growing", not "loss".
        is_fattening=i <= ZERO,
    )


def lifetime_cost(
    *,
    purchase_price: Decimal | None,
    purchase_date: date | None,
    feed: list[FeedCharge],
    medicine: list[MedCharge],
    points: list[WeightPoint],
    today: date,
    head_count: int = 1,
) -> LifetimeCost:
    """Everything put into this animal since it arrived or was born here.

    Farm-private. Rule 5: this must never reach a public response.
    """
    bought = money(purchase_price) if purchase_price else ZERO
    f = money(sum((c.cost for c in feed), ZERO))
    m = money(sum((c.cost for c in medicine if c.cost), ZERO))
    ordered = sort_points(points)

    start = purchase_date or (ordered[0].on if ordered else today)
    held = max((today - start).days, 0)

    # Live weight of the whole record: one animal, or every bird in the flock.
    latest_kg = (ordered[-1].kg * Decimal(max(head_count, 1))) if ordered else None
    total = money(bought + f + m)
    per_kg = money(total / latest_kg) if latest_kg and latest_kg > ZERO else None

    return LifetimeCost(
        purchase_price=bought,
        feed_cost=f,
        medicine_cost=m,
        total=total,
        days_held=held,
        cost_per_kg_live=per_kg,
    )


def profit_at_price(asking_price: Decimal, lifetime: LifetimeCost) -> Decimal:
    """Farm-private. What is left after everything already spent."""
    return money(Decimal(asking_price) - lifetime.total)
