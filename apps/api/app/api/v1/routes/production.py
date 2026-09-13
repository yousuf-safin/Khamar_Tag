"""Milk and eggs.

Saving the same day twice replaces rather than adds — the sheet is "today's
milk", and a farmer correcting a number expects the number to be corrected.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, status
from sqlalchemy import select

from app.api.deps import FarmDep, SessionDep, TodayDep
from app.api.v1 import loaders
from app.core.constants import DEFAULT_EGG_PRICE, DEFAULT_MILK_PRICE, ProductionKind, Species
from app.models.production import ProductionEntry
from app.schemas.entries import ProductionCreate, ProductionOut

router = APIRouter(prefix="/animals/{animal_id}/production", tags=["production"])


def _out(entry: ProductionEntry) -> ProductionOut:
    return ProductionOut(
        id=entry.id,
        created_at=entry.created_at,
        updated_at=entry.updated_at,
        animal_id=entry.animal_id,
        recorded_on=entry.recorded_on,
        kind=entry.kind,
        quantity=entry.quantity,
        unit_price=entry.unit_price,
        value=entry.value,
    )


@router.get("", response_model=list[ProductionOut])
async def list_production(
    animal_id: uuid.UUID, session: SessionDep, farm: FarmDep
) -> list[ProductionOut]:
    animal = await loaders.get_animal(session, farm, animal_id)
    return [_out(p) for p in animal.production]


@router.post("", response_model=ProductionOut, status_code=status.HTTP_201_CREATED)
async def add_production(
    animal_id: uuid.UUID,
    payload: ProductionCreate,
    session: SessionDep,
    farm: FarmDep,
    today: TodayDep,
) -> ProductionOut:
    animal = await loaders.get_animal(session, farm, animal_id)

    kind = payload.kind or (
        ProductionKind.EGG if Species(animal.species) is Species.HEN else ProductionKind.MILK
    )
    price = payload.unit_price
    if price is None:
        price = DEFAULT_EGG_PRICE if kind is ProductionKind.EGG else DEFAULT_MILK_PRICE
    on = payload.recorded_on or today

    existing = (
        await session.execute(
            select(ProductionEntry).where(
                ProductionEntry.animal_id == animal.id,
                ProductionEntry.recorded_on == on,
                ProductionEntry.kind == kind,
            )
        )
    ).scalar_one_or_none()

    if existing is not None:
        existing.quantity = payload.quantity
        existing.unit_price = price
        await session.flush()
        return _out(existing)

    entry = ProductionEntry(
        animal_id=animal.id,
        recorded_on=on,
        kind=kind,
        quantity=payload.quantity,
        unit_price=price,
    )
    if payload.id is not None:
        entry.id = payload.id
    session.add(entry)
    await session.flush()
    return _out(entry)
