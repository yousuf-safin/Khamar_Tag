"""Animals, and the derived numbers the herd row and the detail header show."""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

from app.core.constants import AnimalStatus, BreedingState, ProductionKind, Sex
from app.schemas.common import ORMModel, Timestamped


class AnimalCreate(BaseModel):
    # Client-generated so a record can be created offline and synced later.
    id: uuid.UUID | None = None
    name: str = Field(min_length=1, max_length=80)
    # A species code (e.g. "cow"), resolved against the species catalogue —
    # see GET /species. Unknown or deactivated codes are rejected server-side.
    species: str = Field(min_length=1, max_length=30)
    sex: Sex
    breed: str | None = Field(default=None, max_length=120)
    date_of_birth: date | None = None
    head_count: int = Field(default=1, ge=1)
    purchase_date: date | None = None
    purchase_price: Decimal | None = Field(default=None, ge=0)
    mother_id: uuid.UUID | None = None
    # Optional: a first weigh-in saved with the animal, as the Add screen does.
    weight_kg: Decimal | None = Field(default=None, gt=0)
    # Optional: a tag the farm already uses. Generated when absent.
    tag: str | None = Field(default=None, max_length=20)


class AnimalUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    breed: str | None = Field(default=None, max_length=120)
    date_of_birth: date | None = None
    head_count: int | None = Field(default=None, ge=1)
    purchase_date: date | None = None
    purchase_price: Decimal | None = Field(default=None, ge=0)
    status: AnimalStatus | None = None
    mother_id: uuid.UUID | None = None


class AnimalTagUpdate(BaseModel):
    tag: str = Field(min_length=1, max_length=20)


class GrowthOut(BaseModel):
    latest_kg: Decimal | None = None
    latest_on: date | None = None
    first_kg: Decimal | None = None
    first_on: date | None = None
    total_gain_kg: Decimal
    days_on_record: int
    adg: Decimal | None = None
    normal_low: Decimal
    normal_high: Decimal
    below_normal: bool
    weigh_in_count: int
    days_since_weighing: int | None = None
    needs_weighing: bool


class PnLOut(BaseModel):
    days: int
    feed_cost: Decimal
    medicine_cost: Decimal
    income: Decimal
    net: Decimal
    is_fattening: bool


class BreedingOut(ORMModel):
    id: uuid.UUID | None = None
    state: BreedingState
    mated_on: date | None = None
    expected_delivery_on: date | None = None
    delivered_on: date | None = None
    days_to_delivery: int | None = None
    delivery_alert: bool = False
    offspring_count: int = 0
    lay_rate_percent: Decimal | None = None


class ListingOut(ORMModel):
    id: uuid.UUID
    asking_price: Decimal
    status: str
    listed_at: object | None = None


class AnimalOut(Timestamped):
    """The herd row and the detail header. Costs here are farm-private."""

    farm_id: uuid.UUID
    tag: str
    name: str
    species: str  # species code, e.g. "cow"
    breed: str | None = None
    sex: Sex
    date_of_birth: date | None = None
    age_days: int | None = None
    head_count: int
    purchase_date: date | None = None
    purchase_price: Decimal | None = None
    status: AnimalStatus
    mother_id: uuid.UUID | None = None

    latest_weight_kg: Decimal | None = None
    latest_weight_on: date | None = None
    adg: Decimal | None = None
    below_normal: bool = False
    # None for a member without finance.view — see api/v1/presenters.py.
    feed_cost_per_day: Decimal | None = None
    production_per_day: Decimal
    production_kind: ProductionKind | None = None
    breeding_state: BreedingState | None = None
    for_sale: bool = False
    asking_price: Decimal | None = None
    # Always sent, so these are required on the wire rather than merely defaulted.
    photo_months: list[str]
    public_url: str | None = None


class AnimalDetail(AnimalOut):
    """Everything the five tabs need in one request — the phone is on 3G."""

    growth: GrowthOut
    # The whole profit tab is None for a member without finance.view — see
    # api/v1/presenters.py. Not merely hidden client-side: the value never
    # reaches the wire.
    pnl: PnLOut | None = None
    cost_per_kg_gain: Decimal | None = None
    lifetime_cost: Decimal | None = None
    lifetime_feed_cost: Decimal | None = None
    lifetime_medicine_cost: Decimal | None = None
    lifetime_days: int | None = None
    cost_per_kg_live: Decimal | None = None
    profit_at_asking_price: Decimal | None = None
    breeding: BreedingOut | None = None
    offspring: list[OffspringOut]


class OffspringOut(BaseModel):
    id: uuid.UUID
    tag: str
    name: str
    date_of_birth: date | None = None


AnimalDetail.model_rebuild()
