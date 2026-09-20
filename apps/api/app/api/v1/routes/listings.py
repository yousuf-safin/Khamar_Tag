"""The sell page.

Listing an animal is what makes it public; the buyer page itself is readable
either way, but only listed animals show a price and appear in /listings.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CanViewFinanceDep, FarmDep, RequireListingManage, SessionDep, TodayDep
from app.api.v1 import loaders, presenters
from app.core.constants import ListingStatus
from app.models.listing import Listing
from app.schemas.animal import AnimalDetail, AnimalOut
from app.schemas.entries import ListingCreate

router = APIRouter(tags=["listings"])


@router.get("/listings", response_model=list[AnimalOut])
async def list_listings(
    session: SessionDep, farm: FarmDep, today: TodayDep, can_view_finance: CanViewFinanceDep
) -> list[AnimalOut]:
    animals = await loaders.list_animals(session, farm, for_sale=True)
    return [presenters.animal_out(a, today, can_view_finance=can_view_finance) for a in animals]


@router.post(
    "/animals/{animal_id}/listing",
    response_model=AnimalDetail,
    status_code=status.HTTP_201_CREATED,
)
async def create_listing(
    animal_id: uuid.UUID,
    payload: ListingCreate,
    session: SessionDep,
    farm: FarmDep,
    today: TodayDep,
    can_view_finance: CanViewFinanceDep,
    _: RequireListingManage,
) -> AnimalDetail:
    animal = await loaders.get_animal(session, farm, animal_id)

    existing = presenters.active_listing(animal)
    if existing is not None:
        # Changing the price is the common case; keep one active listing.
        existing.asking_price = payload.asking_price
    else:
        listing = Listing(animal_id=animal.id, asking_price=payload.asking_price)
        session.add(listing)
        animal.listings.append(listing)

    await session.flush()
    offspring = await loaders.get_offspring(session, animal)
    return presenters.animal_detail(animal, today, offspring, can_view_finance=can_view_finance)


@router.delete("/animals/{animal_id}/listing", response_model=AnimalDetail)
async def delete_listing(
    animal_id: uuid.UUID,
    session: SessionDep,
    farm: FarmDep,
    today: TodayDep,
    can_view_finance: CanViewFinanceDep,
    _: RequireListingManage,
) -> AnimalDetail:
    animal = await loaders.get_animal(session, farm, animal_id)
    listing = presenters.active_listing(animal)
    if listing is None:
        raise HTTPException(status_code=404, detail="This animal is not listed")

    listing.status = ListingStatus.WITHDRAWN
    listing.delisted_at = datetime.now(UTC)
    await session.flush()
    offspring = await loaders.get_offspring(session, animal)
    return presenters.animal_detail(animal, today, offspring, can_view_finance=can_view_finance)
