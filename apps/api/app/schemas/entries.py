"""The four things a farmer logs: weight, feed, production, health.

Every create schema accepts a client-generated `id` so an entry made with no
network keeps its identity when it syncs.
"""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

from app.core.constants import HealthKind, ProductionKind
from app.schemas.common import Timestamped


class WeightCreate(BaseModel):
    id: uuid.UUID | None = None
    recorded_on: date | None = None  # defaults to today on the server
    weight_kg: Decimal = Field(gt=0)
    note: str | None = Field(default=None, max_length=240)


class WeightOut(Timestamped):
    animal_id: uuid.UUID
    recorded_on: date
    weight_kg: Decimal
    note: str | None = None


class FeedItemCreate(BaseModel):
    id: uuid.UUID | None = None
    name_en: str = Field(min_length=1, max_length=80)
    name_bn: str | None = Field(default=None, max_length=80)
    price_per_kg: Decimal = Field(ge=0)


class FeedItemUpdate(BaseModel):
    name_en: str | None = Field(default=None, min_length=1, max_length=80)
    name_bn: str | None = Field(default=None, max_length=80)
    price_per_kg: Decimal | None = Field(default=None, ge=0)
    is_active: bool | None = None


class FeedItemOut(Timestamped):
    farm_id: uuid.UUID
    name_en: str
    name_bn: str | None = None
    price_per_kg: Decimal
    is_active: bool


class FeedEntryCreate(BaseModel):
    id: uuid.UUID | None = None
    fed_on: date | None = None
    feed_item_id: uuid.UUID
    quantity_kg: Decimal = Field(gt=0)
    # Omitted in normal use: the server snapshots quantity x today's price.
    cost: Decimal | None = Field(default=None, ge=0)


class FeedEntryOut(Timestamped):
    animal_id: uuid.UUID
    fed_on: date
    feed_item_id: uuid.UUID | None = None
    feed_name_en: str | None = None
    feed_name_bn: str | None = None
    quantity_kg: Decimal
    cost: Decimal


class ProductionCreate(BaseModel):
    id: uuid.UUID | None = None
    recorded_on: date | None = None
    kind: ProductionKind | None = None  # inferred from the species when absent
    quantity: Decimal = Field(ge=0)
    unit_price: Decimal | None = Field(default=None, ge=0)


class ProductionOut(Timestamped):
    animal_id: uuid.UUID
    recorded_on: date
    kind: ProductionKind
    quantity: Decimal
    unit_price: Decimal
    value: Decimal


class HealthCreate(BaseModel):
    id: uuid.UUID | None = None
    occurred_on: date | None = None
    kind: HealthKind
    title: str = Field(min_length=1, max_length=120)
    notes: str | None = None
    cost: Decimal | None = Field(default=None, ge=0)
    next_due_on: date | None = None


class HealthOut(Timestamped):
    animal_id: uuid.UUID
    occurred_on: date
    kind: HealthKind
    title: str
    notes: str | None = None
    cost: Decimal | None = None
    next_due_on: date | None = None


class BreedingUpdate(BaseModel):
    id: uuid.UUID | None = None
    state: str | None = None
    mated_on: date | None = None
    delivered_on: date | None = None
    offspring_count: int | None = Field(default=None, ge=0)


class PhotoOut(Timestamped):
    animal_id: uuid.UUID
    taken_on: date
    month_key: str
    url: str
    is_cover: bool


class ListingCreate(BaseModel):
    asking_price: Decimal = Field(gt=0)
