"""Vaccines and treatment. `next_due_on` is what the alert list reads."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, status

from app.api.deps import FarmDep, RequireHealthLog, SessionDep, TodayDep
from app.api.v1 import loaders
from app.models.health import HealthRecord
from app.schemas.entries import HealthCreate, HealthOut

router = APIRouter(prefix="/animals/{animal_id}/health", tags=["health"])


@router.get("", response_model=list[HealthOut])
async def list_health(animal_id: uuid.UUID, session: SessionDep, farm: FarmDep) -> list[HealthOut]:
    animal = await loaders.get_animal(session, farm, animal_id)
    return [HealthOut.model_validate(h) for h in animal.health_records]


@router.post("", response_model=HealthOut, status_code=status.HTTP_201_CREATED)
async def add_health(
    animal_id: uuid.UUID,
    payload: HealthCreate,
    session: SessionDep,
    farm: FarmDep,
    today: TodayDep,
    _: RequireHealthLog,
) -> HealthOut:
    animal = await loaders.get_animal(session, farm, animal_id)
    record = HealthRecord(
        animal_id=animal.id,
        occurred_on=payload.occurred_on or today,
        kind=payload.kind,
        title=payload.title,
        notes=payload.notes,
        cost=payload.cost,
        next_due_on=payload.next_due_on,
    )
    if payload.id is not None:
        record.id = payload.id
    session.add(record)
    await session.flush()
    return HealthOut.model_validate(record)
