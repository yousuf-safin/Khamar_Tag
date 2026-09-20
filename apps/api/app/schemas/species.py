"""The species/breed catalogue — read-only for every signed-in user.

Super admin CRUD on this catalogue is a separate, later surface (the admin
panel); this is just what the Add Animal picker and the client-side growth/
breeding math (which now reads gestation days and gain bands off the row,
not a hardcoded table) need to see.
"""

from __future__ import annotations

import uuid
from decimal import Decimal

from pydantic import BaseModel

from app.core.constants import AnimalGroup, ProductionKind


class SpeciesOut(BaseModel):
    id: uuid.UUID
    code: str
    name_en: str
    name_bn: str
    animal_group: AnimalGroup
    tag_prefix: str
    production_kind: ProductionKind | None = None
    gestation_days: int | None = None
    normal_gain_low: Decimal
    normal_gain_high: Decimal
    typical_unit: str
    icon: str | None = None
    sort_order: int


class BreedOut(BaseModel):
    id: uuid.UUID
    name_en: str
    name_bn: str
    notes: str | None = None
