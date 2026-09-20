"""Weigh-ins."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, status

from app.api.deps import FarmDep, RequireWeightLog, SessionDep, TodayDep
from app.api.v1 import loaders
from app.models.weight import WeightEntry
from app.schemas.entries import WeightCreate, WeightOut

router = APIRouter(prefix="/animals/{animal_id}/weights", tags=["weights"])


@router.get("", response_model=list[WeightOut])
async def list_weights(animal_id: uuid.UUID, session: SessionDep, farm: FarmDep) -> list[WeightOut]:
    animal = await loaders.get_animal(session, farm, animal_id)
    return [WeightOut.model_validate(w) for w in animal.weights]


@router.post("", response_model=WeightOut, status_code=status.HTTP_201_CREATED)
async def add_weight(
    animal_id: uuid.UUID,
    payload: WeightCreate,
    session: SessionDep,
    farm: FarmDep,
    today: TodayDep,
    _: RequireWeightLog,
) -> WeightOut:
    animal = await loaders.get_animal(session, farm, animal_id)
    entry = WeightEntry(
        animal_id=animal.id,
        recorded_on=payload.recorded_on or today,
        weight_kg=payload.weight_kg,
        note=payload.note,
    )
    if payload.id is not None:
        entry.id = payload.id
    session.add(entry)
    await session.flush()
    return WeightOut.model_validate(entry)
