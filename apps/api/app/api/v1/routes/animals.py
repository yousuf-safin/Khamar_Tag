"""The herd list and one animal's record."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.api.deps import (
    CanViewFinanceDep,
    FarmDep,
    RequireAnimalArchive,
    RequireAnimalCreate,
    RequireAnimalEdit,
    RequireOwner,
    SessionDep,
    TodayDep,
)
from app.api.v1 import loaders, presenters
from app.core.constants import AnimalStatus, Sex
from app.core.permissions import scoped_query
from app.models.animal import Animal
from app.models.breeding import BreedingRecord
from app.models.farm import Farm
from app.models.species import Species
from app.models.tag_history import TagHistory
from app.models.weight import WeightEntry
from app.schemas.animal import AnimalCreate, AnimalDetail, AnimalOut, AnimalTagUpdate, AnimalUpdate
from app.services import breeding as breeding_svc
from app.services import qr

router = APIRouter(prefix="/animals", tags=["animals"])


async def _species_by_code(session: SessionDep, code: str) -> Species:
    stmt = select(Species).where(Species.code == code, Species.is_active.is_(True))
    species = (await session.execute(stmt)).scalar_one_or_none()
    if species is None:
        raise HTTPException(status_code=400, detail=f"Unknown species '{code}'")
    return species


async def _next_tag(session: SessionDep, farm: Farm, species_prefix: str) -> str:
    tags = (
        (await session.execute(select(Animal.tag).where(Animal.farm_id == farm.id))).scalars().all()
    )
    sequence = qr.next_sequence(list(tags), farm.tag_prefix, species_prefix)
    return qr.build_tag(farm.tag_prefix, species_prefix, sequence)


@router.get("", response_model=list[AnimalOut])
async def list_animals(
    session: SessionDep,
    farm: FarmDep,
    today: TodayDep,
    can_view_finance: CanViewFinanceDep,
    species: str | None = None,
    sex: Sex | None = None,
    status: AnimalStatus | None = None,
    for_sale: bool | None = Query(default=None),
) -> list[AnimalOut]:
    animals = await loaders.list_animals(
        session, farm, species=species, sex=sex, status=status, for_sale=for_sale
    )
    return [presenters.animal_out(a, today, can_view_finance=can_view_finance) for a in animals]


@router.post("", response_model=AnimalDetail, status_code=status.HTTP_201_CREATED)
async def create_animal(
    payload: AnimalCreate,
    session: SessionDep,
    farm: FarmDep,
    today: TodayDep,
    can_view_finance: CanViewFinanceDep,
    _: RequireAnimalCreate,
) -> AnimalDetail:
    species = await _species_by_code(session, payload.species)
    tag = payload.tag or await _next_tag(session, farm, species.tag_prefix)

    clash = (
        await session.execute(scoped_query(Animal, farm.id).where(Animal.tag == tag))
    ).scalar_one_or_none()
    if clash is not None:
        raise HTTPException(status_code=409, detail=f"Tag {tag} is already used on this farm")

    animal = Animal(
        farm_id=farm.id,
        tag=tag,
        name=payload.name,
        species_id=species.id,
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
    state = breeding_svc.default_state(species.gestation_days, payload.sex)
    if state is not None:
        animal.breeding_records.append(BreedingRecord(state=state))

    await session.flush()
    loaded = await loaders.get_animal(session, farm, animal.id)
    return presenters.animal_detail(loaded, today, [], can_view_finance=can_view_finance)


@router.get("/{animal_id}", response_model=AnimalDetail)
async def get_animal(
    animal_id: uuid.UUID,
    session: SessionDep,
    farm: FarmDep,
    today: TodayDep,
    can_view_finance: CanViewFinanceDep,
) -> AnimalDetail:
    animal = await loaders.get_animal(session, farm, animal_id)
    offspring = await loaders.get_offspring(session, animal)
    return presenters.animal_detail(animal, today, offspring, can_view_finance=can_view_finance)


@router.patch("/{animal_id}", response_model=AnimalDetail)
async def update_animal(
    animal_id: uuid.UUID,
    payload: AnimalUpdate,
    session: SessionDep,
    farm: FarmDep,
    today: TodayDep,
    can_view_finance: CanViewFinanceDep,
    _: RequireAnimalEdit,
) -> AnimalDetail:
    animal = await loaders.get_animal(session, farm, animal_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(animal, field, value)
    await session.flush()
    offspring = await loaders.get_offspring(session, animal)
    return presenters.animal_detail(animal, today, offspring, can_view_finance=can_view_finance)


@router.patch("/{animal_id}/tag", response_model=AnimalDetail)
async def update_animal_tag(
    animal_id: uuid.UUID,
    payload: AnimalTagUpdate,
    session: SessionDep,
    farm: FarmDep,
    today: TodayDep,
    can_view_finance: CanViewFinanceDep,
    member: RequireOwner,
) -> AnimalDetail:
    """Owner only, regardless of permissions — see app/api/deps.py:require_owner.

    The old tag keeps resolving: app/api/v1/routes/public.py checks
    tag_history and 301s to the new one, so a printed QR never dead-ends.
    """
    animal = await loaders.get_animal(session, farm, animal_id)
    new_tag = payload.tag.strip()

    if new_tag != animal.tag:
        clash = (
            await session.execute(scoped_query(Animal, farm.id).where(Animal.tag == new_tag))
        ).scalar_one_or_none()
        if clash is not None:
            raise HTTPException(
                status_code=409, detail=f"Tag {new_tag} is already used on this farm"
            )

        session.add(
            TagHistory(
                animal_id=animal.id,
                old_tag=animal.tag,
                new_tag=new_tag,
                changed_by=member.user_id,
            )
        )
        animal.tag = new_tag
        await session.flush()

    offspring = await loaders.get_offspring(session, animal)
    return presenters.animal_detail(animal, today, offspring, can_view_finance=can_view_finance)


@router.delete("/{animal_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_animal(
    animal_id: uuid.UUID, session: SessionDep, farm: FarmDep, _: RequireAnimalArchive
) -> None:
    """Archives rather than deletes. A record with history in it is evidence."""
    animal = await loaders.get_animal(session, farm, animal_id)
    animal.status = AnimalStatus.ARCHIVED
    await session.flush()
