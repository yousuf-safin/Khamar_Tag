"""The Money screen and the due list."""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from pydantic import BaseModel

from app.core.constants import ProductionKind


class AnimalLine(BaseModel):
    """One row in 'feed cost per animal' and in 'which animals earn'."""

    animal_id: uuid.UUID
    tag: str
    name: str
    species: str  # species code, e.g. "cow"
    feed_cost: Decimal
    medicine_cost: Decimal
    income: Decimal
    net: Decimal
    is_fattening: bool
    production_per_day: Decimal
    production_kind: ProductionKind | None = None


class FeedPriceLine(BaseModel):
    id: uuid.UUID
    name_en: str
    name_bn: str | None = None
    price_per_kg: Decimal


class SummaryResponse(BaseModel):
    days: int
    as_of: date
    animal_count: int
    feed_cost: Decimal
    medicine_cost: Decimal
    income: Decimal
    net: Decimal
    milk_litres: Decimal
    egg_count: Decimal
    feed_share_percent: int
    per_animal: list[AnimalLine]
    feed_prices: list[FeedPriceLine]


class AlertOut(BaseModel):
    animal_id: uuid.UUID
    tag: str
    name: str
    kind: str
    message: str
    due_on: date | None = None
    overdue: bool


class AlertsResponse(BaseModel):
    as_of: date
    count: int
    alerts: list[AlertOut]


class HerdStats(BaseModel):
    """The four tiles above the herd list."""

    animal_count: int
    # None for a member without finance.view — see api/v1/routes/reports.py.
    feed_cost_today: Decimal | None = None
    milk_litres_today: Decimal
    egg_count_today: Decimal
