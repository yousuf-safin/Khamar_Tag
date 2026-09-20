"""Current breeding status. PUT because there is only ever one current state."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException

from app.api.deps import FarmDep, RequireAnimalEdit, SessionDep, TodayDep
from app.api.v1 import loaders, presenters
from app.core.constants import BreedingState, Sex
from app.models.breeding import BreedingRecord
from app.schemas.animal import BreedingOut
from app.schemas.entries import BreedingUpdate
from app.services import breeding as breeding_svc
from app.services import reporting

router = APIRouter(prefix="/animals/{animal_id}/breeding", tags=["breeding"])


@router.get("", response_model=BreedingOut | None)
async def get_breeding(
    animal_id: uuid.UUID, session: SessionDep, farm: FarmDep, today: TodayDep
) -> BreedingOut | None:
    animal = await loaders.get_animal(session, farm, animal_id)
    return presenters.breeding_out(animal, today)


@router.put("", response_model=BreedingOut)
async def set_breeding(
    animal_id: uuid.UUID,
    payload: BreedingUpdate,
    session: SessionDep,
    farm: FarmDep,
    today: TodayDep,
    _: RequireAnimalEdit,
) -> BreedingOut:
    animal = await loaders.get_animal(session, farm, animal_id)
    if Sex(animal.sex) is not Sex.FEMALE:
        raise HTTPException(status_code=400, detail="Only females carry a breeding record")

    current = reporting.current_breeding(animal)
    base_state = current.state if current else BreedingState.DRY

    if payload.state:
        try:
            requested = BreedingState(payload.state)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Unknown breeding state") from exc
    else:
        requested = base_state

    # The state machine has the last word: it turns a fresh mating date into
    # `pregnant`, and keeps a poultry flock on `laying`.
    state = breeding_svc.next_state(
        gestation_days=animal.species.gestation_days,
        current=requested,
        mated_on=payload.mated_on
        if payload.mated_on != (current.mated_on if current else None)
        else None,
        delivered_on=payload.delivered_on
        if payload.delivered_on != (current.delivered_on if current else None)
        else None,
    )

    mated_on = (
        payload.mated_on
        if payload.mated_on is not None
        else (current.mated_on if current else None)
    )
    delivered_on = (
        payload.delivered_on
        if payload.delivered_on is not None
        else (current.delivered_on if current else None)
    )

    record = BreedingRecord(
        animal_id=animal.id,
        state=state,
        mated_on=mated_on,
        expected_delivery_on=breeding_svc.expected_delivery(
            animal.species.gestation_days, mated_on
        ),
        delivered_on=delivered_on,
        offspring_count=(
            payload.offspring_count
            if payload.offspring_count is not None
            else (current.offspring_count if current else 0)
        ),
    )
    if payload.id is not None:
        record.id = payload.id
    session.add(record)
    animal.breeding_records.append(record)
    await session.flush()
    return presenters.breeding_out(animal, today)
