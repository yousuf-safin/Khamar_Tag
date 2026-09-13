"""The Money screen and the due list."""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

from app.core.constants import ProductionKind, Species


class AnimalLine(BaseModel):
    """One row in 'feed cost per animal' and in 'which animals earn'."""

    animal_id: uuid.UUID
    tag: str
    name: str
    species: Species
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
    per_animal: list[AnimalLine] = Field(default_factory=list)
    feed_prices: list[FeedPriceLine] = Field(default_factory=list)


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
    alerts: list[AlertOut] = Field(default_factory=list)


class HerdStats(BaseModel):
    """The four tiles above the herd list."""

    animal_count: int
    feed_cost_today: Decimal
    milk_litres_today: Decimal
    egg_count_today: Decimal
