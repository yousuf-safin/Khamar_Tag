"""The animal catalogue: read-only, for any signed-in user on any farm.

Not farm-scoped — species and breeds are a platform-wide list, not something
a farm owns. Super admin CRUD on this catalogue is a later, separate surface.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.deps import SessionDep, UserDep
from app.models.breed import Breed
from app.models.species import Species
from app.schemas.species import BreedOut, SpeciesOut

router = APIRouter(prefix="/species", tags=["species"])


@router.get("", response_model=list[SpeciesOut])
async def list_species(session: SessionDep, _: UserDep) -> list[SpeciesOut]:
    stmt = select(Species).where(Species.is_active.is_(True)).order_by(Species.sort_order)
    rows = (await session.execute(stmt)).scalars().all()
    return [SpeciesOut.model_validate(row, from_attributes=True) for row in rows]


@router.get("/{species_id}/breeds", response_model=list[BreedOut])
async def list_breeds(species_id: uuid.UUID, session: SessionDep, _: UserDep) -> list[BreedOut]:
    species = await session.get(Species, species_id)
    if species is None or not species.is_active:
        raise HTTPException(status_code=404, detail="No such species")

    stmt = (
        select(Breed)
        .where(Breed.species_id == species_id, Breed.is_active.is_(True))
        .order_by(Breed.name_en)
    )
    rows = (await session.execute(stmt)).scalars().all()
    return [BreedOut.model_validate(row, from_attributes=True) for row in rows]
