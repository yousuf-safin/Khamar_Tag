"""The herd list and one animal's record."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.api.deps import FarmDep, SessionDep, TodayDep
from app.api.v1 import loaders, presenters
from app.core.constants import AnimalStatus, Sex, Species
from app.models.animal import Animal
from app.models.breeding import BreedingRecord
from app.models.weight import WeightEntry
from app.schemas.animal import AnimalCreate, AnimalDetail, AnimalOut, AnimalUpdate
from app.services import breeding as breeding_svc
from app.services import qr

router = APIRouter(prefix="/animals", tags=["animals"])


async def _next_tag(session: SessionDep, farm_id: uuid.UUID, species: Species) -> str:
    tags = (
        (await session.execute(select(Animal.tag).where(Animal.farm_id == farm_id))).scalars().all()
    )
    return qr.build_tag(species, qr.next_sequence(list(tags), species))


@router.get("", response_model=list[AnimalOut])
async def list_animals(
    session: SessionDep,
    farm: FarmDep,
    today: TodayDep,
    species: Species | None = None,
    sex: Sex | None = None,
    status: AnimalStatus | None = None,
    for_sale: bool | None = Query(default=None),
) -> list[AnimalOut]:
    animals = await loaders.list_animals(
        session, farm, species=species, sex=sex, status=status, for_sale=for_sale
    )
    return [presenters.animal_out(a, today) for a in animals]


@router.post("", response_model=AnimalDetail, status_code=status.HTTP_201_CREATED)
async def create_animal(
    payload: AnimalCreate, session: SessionDep, farm: FarmDep, today: TodayDep
) -> AnimalDetail:
    tag = payload.tag or await _next_tag(session, farm.id, payload.species)

    clash = (
        await session.execute(select(Animal).where(Animal.farm_id == farm.id, Animal.tag == tag))
    ).scalar_one_or_none()
    if clash is not None:
        raise HTTPException(status_code=409, detail=f"Tag {tag} is already used on this farm")

    animal = Animal(
        farm_id=farm.id,
        tag=tag,
        name=payload.name,
        species=payload.species,
        breed=payload.breed,
        sex=payload.sex,
        date_of_birth=payload.date_of_birth,
        head_count=payload.head_count,
        purchase_date=payload.purchase_date,
        purchase_price=payload.purchase_price,
        mother_id=payload.mother_id,
    )
    if payload.id is not None:
        animal.id = payload.id
    session.add(animal)

    # The Add screen captures a weight, so save it as the first weigh-in.
    if payload.weight_kg is not None:
        animal.weights.append(
            WeightEntry(recorded_on=payload.purchase_date or today, weight_kg=payload.weight_kg)
        )

    # Females start with a breeding row so the Milk/Eggs tab has something to show.
    state = breeding_svc.default_state(payload.species, payload.sex)
    if state is not None:
        animal.breeding_records.append(BreedingRecord(state=state))

    await session.flush()
    loaded = await loaders.get_animal(session, farm, animal.id)
    return presenters.animal_detail(loaded, today, [])


@router.get("/{animal_id}", response_model=AnimalDetail)
async def get_animal(
    animal_id: uuid.UUID, session: SessionDep, farm: FarmDep, today: TodayDep
) -> AnimalDetail:
    animal = await loaders.get_animal(session, farm, animal_id)
    offspring = await loaders.get_offspring(session, animal)
    return presenters.animal_detail(animal, today, offspring)


@router.patch("/{animal_id}", response_model=AnimalDetail)
async def update_animal(
    animal_id: uuid.UUID,
    payload: AnimalUpdate,
    session: SessionDep,
    farm: FarmDep,
    today: TodayDep,
) -> AnimalDetail:
    animal = await loaders.get_animal(session, farm, animal_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(animal, field, value)
    await session.flush()
    offspring = await loaders.get_offspring(session, animal)
    return presenters.animal_detail(animal, today, offspring)


@router.delete("/{animal_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_animal(animal_id: uuid.UUID, session: SessionDep, farm: FarmDep) -> None:
    """Archives rather than deletes. A record with history in it is evidence."""
    animal = await loaders.get_animal(session, farm, animal_id)
    animal.status = AnimalStatus.ARCHIVED
    await session.flush()
