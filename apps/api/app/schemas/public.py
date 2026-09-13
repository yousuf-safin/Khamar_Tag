"""The buyer page.

This module is the enforcement point for rule 5. Nothing here has a field for
purchase price, feed cost, medicine cost, margin, or the farmer's phone number,
so no amount of careless wiring in the route can leak them —
`tests/test_api_public.py` asserts it stays that way.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

from app.core.constants import ProductionKind, Sex, Species


class PublicWeightPoint(BaseModel):
    recorded_on: date
    weight_kg: Decimal


class PublicHealthRecord(BaseModel):
    occurred_on: date
    kind: str
    title: str
    # Deliberately no `cost`.


class PublicSeller(BaseModel):
    """Display name and district only. No phone, no address, no user id."""

    name: str
    district: str | None = None
    animals_on_record: int
    keeping_records_since: date | None = None


class PublicAnimal(BaseModel):
    tag: str
    name: str
    species: Species
    breed: str | None = None
    sex: Sex
    date_of_birth: date | None = None
    age_days: int | None = None
    head_count: int

    latest_weight_kg: Decimal | None = None
    latest_weight_on: date | None = None
    weigh_in_count: int
    weight_history: list[PublicWeightPoint] = Field(default_factory=list)

    photo_months: list[str] = Field(default_factory=list)
    photo_urls: list[str] = Field(default_factory=list)
    vaccinations: list[PublicHealthRecord] = Field(default_factory=list)

    production_per_day: Decimal | None = None
    production_kind: ProductionKind | None = None
    offspring_count: int = 0
    expected_delivery_on: date | None = None

    for_sale: bool = False
    asking_price: Decimal | None = None
    seller: PublicSeller
    public_url: str
