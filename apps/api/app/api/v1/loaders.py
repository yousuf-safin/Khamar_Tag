"""Queries that load an animal with everything hanging off it.

Async SQLAlchemy will not lazy-load, so every relationship the presenters touch
has to be eager-loaded here. One selectin query per collection is still a small
number of round trips, and it keeps the herd screen to a single request — which
matters more than the joins do on a 3G connection.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.constants import AnimalStatus, Sex
from app.core.permissions import scoped_query
from app.models.animal import Animal
from app.models.farm import Farm
from app.models.species import Species
from app.models.tag_history import TagHistory

ANIMAL_LOADS = (
    selectinload(Animal.weights),
    selectinload(Animal.feed_entries),
    selectinload(Animal.production),
    selectinload(Animal.health_records),
    selectinload(Animal.breeding_records),
    selectinload(Animal.photos),
    selectinload(Animal.listings),
)


def animal_query(farm_id: uuid.UUID):
    return scoped_query(Animal, farm_id).options(*ANIMAL_LOADS)


async def list_animals(
    session: AsyncSession,
    farm: Farm,
    *,
    species: str | None = None,
    sex: Sex | None = None,
    status: AnimalStatus | None = None,
    for_sale: bool | None = None,
) -> list[Animal]:
    stmt = animal_query(farm.id)
    if species is not None:
        stmt = stmt.join(Animal.species).where(Species.code == species)
    if sex is not None:
        stmt = stmt.where(Animal.sex == sex)
    if status is not None:
        stmt = stmt.where(Animal.status == status)
    else:
        stmt = stmt.where(Animal.status == AnimalStatus.ACTIVE)

    animals: Sequence[Animal] = (await session.execute(stmt.order_by(Animal.tag))).scalars().all()

    if for_sale is not None:
        from app.api.v1.presenters import active_listing

        animals = [a for a in animals if (active_listing(a) is not None) == for_sale]
    return list(animals)


async def get_animal(session: AsyncSession, farm: Farm, animal_id: uuid.UUID) -> Animal:
    animal = (
        await session.execute(animal_query(farm.id).where(Animal.id == animal_id))
    ).scalar_one_or_none()
    if animal is None:
        raise HTTPException(status_code=404, detail="Animal not found")
    return animal


async def get_offspring(session: AsyncSession, animal: Animal) -> list[Animal]:
    rows = (
        await session.execute(
            select(Animal).where(Animal.mother_id == animal.id).order_by(Animal.date_of_birth)
        )
    ).scalars()
    return list(rows)


async def get_animal_by_tag(session: AsyncSession, tag: str) -> Animal | None:
    """Public lookup. Tags are unique per farm; a collision across farms is
    vanishingly unlikely with the generated sequence, and the newest wins."""
    stmt = (
        select(Animal)
        .where(Animal.tag == tag)
        .where(Animal.status != AnimalStatus.ARCHIVED)
        .options(*ANIMAL_LOADS, selectinload(Animal.farm).selectinload(Farm.owner))
        .order_by(Animal.created_at.desc())
        .limit(1)
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def current_tag_for_old_tag(session: AsyncSession, tag: str) -> str | None:
    """An old, re-tagged QR still has to go somewhere.

    Looks the tag up in tag_history and returns the animal's *current* tag —
    not just the one recorded in that row, in case of more than one re-tag.
    """
    row = (
        await session.execute(
            select(TagHistory)
            .where(TagHistory.old_tag == tag)
            .order_by(TagHistory.changed_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if row is None:
        return None
    animal = await session.get(Animal, row.animal_id)
    return animal.tag if animal else None
