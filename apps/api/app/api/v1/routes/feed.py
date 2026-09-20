"""The feed catalogue a farm edits, and what it fed today.

Editing a price writes a history row and leaves every past entry alone — that
is the whole reason `FeedEntry.cost` is a snapshot.
"""

from __future__ import annotations

import uuid
from decimal import ROUND_HALF_UP, Decimal

from fastapi import APIRouter, HTTPException, status

from app.api.deps import FarmDep, RequireFeedLog, RequireFeedPriceEdit, SessionDep, TodayDep
from app.api.v1 import loaders
from app.core.permissions import scoped_query
from app.models.feed import FeedEntry, FeedItem, FeedPriceHistory
from app.schemas.entries import (
    FeedEntryCreate,
    FeedEntryOut,
    FeedItemCreate,
    FeedItemOut,
    FeedItemUpdate,
)

router = APIRouter(tags=["feed"])


def _entry_out(entry: FeedEntry) -> FeedEntryOut:
    return FeedEntryOut(
        id=entry.id,
        created_at=entry.created_at,
        updated_at=entry.updated_at,
        animal_id=entry.animal_id,
        fed_on=entry.fed_on,
        feed_item_id=entry.feed_item_id,
        feed_name_en=entry.feed_item.name_en if entry.feed_item else None,
        feed_name_bn=entry.feed_item.name_bn if entry.feed_item else None,
        quantity_kg=entry.quantity_kg,
        cost=entry.cost,
    )


@router.get("/feed-items", response_model=list[FeedItemOut])
async def list_feed_items(session: SessionDep, farm: FarmDep) -> list[FeedItemOut]:
    rows = (
        (await session.execute(scoped_query(FeedItem, farm.id).order_by(FeedItem.name_en)))
        .scalars()
        .all()
    )
    return [FeedItemOut.model_validate(r) for r in rows]


@router.post("/feed-items", response_model=FeedItemOut, status_code=status.HTTP_201_CREATED)
async def create_feed_item(
    payload: FeedItemCreate,
    session: SessionDep,
    farm: FarmDep,
    today: TodayDep,
    _: RequireFeedPriceEdit,
) -> FeedItemOut:
    item = FeedItem(
        farm_id=farm.id,
        name_en=payload.name_en,
        name_bn=payload.name_bn,
        price_per_kg=payload.price_per_kg,
    )
    if payload.id is not None:
        item.id = payload.id
    item.price_history.append(
        FeedPriceHistory(price_per_kg=payload.price_per_kg, effective_from=today)
    )
    session.add(item)
    await session.flush()
    return FeedItemOut.model_validate(item)


@router.patch("/feed-items/{item_id}", response_model=FeedItemOut)
async def update_feed_item(
    item_id: uuid.UUID,
    payload: FeedItemUpdate,
    session: SessionDep,
    farm: FarmDep,
    today: TodayDep,
    _: RequireFeedPriceEdit,
) -> FeedItemOut:
    item = (
        await session.execute(scoped_query(FeedItem, farm.id).where(FeedItem.id == item_id))
    ).scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=404, detail="Feed item not found")

    data = payload.model_dump(exclude_unset=True)
    new_price = data.get("price_per_kg")
    for field, value in data.items():
        setattr(item, field, value)

    # A new rate from today. Past feed entries keep the cost they were saved with.
    if new_price is not None:
        session.add(
            FeedPriceHistory(feed_item_id=item.id, price_per_kg=new_price, effective_from=today)
        )

    await session.flush()
    return FeedItemOut.model_validate(item)


@router.get("/animals/{animal_id}/feed", response_model=list[FeedEntryOut])
async def list_feed(animal_id: uuid.UUID, session: SessionDep, farm: FarmDep) -> list[FeedEntryOut]:
    animal = await loaders.get_animal(session, farm, animal_id)
    return [_entry_out(e) for e in animal.feed_entries]


@router.post(
    "/animals/{animal_id}/feed", response_model=FeedEntryOut, status_code=status.HTTP_201_CREATED
)
async def add_feed(
    animal_id: uuid.UUID,
    payload: FeedEntryCreate,
    session: SessionDep,
    farm: FarmDep,
    today: TodayDep,
    _: RequireFeedLog,
) -> FeedEntryOut:
    animal = await loaders.get_animal(session, farm, animal_id)
    item = (
        await session.execute(
            scoped_query(FeedItem, farm.id).where(FeedItem.id == payload.feed_item_id)
        )
    ).scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=404, detail="Feed item not found on this farm")

    cost = payload.cost
    if cost is None:
        cost = (payload.quantity_kg * item.price_per_kg).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    entry = FeedEntry(
        animal_id=animal.id,
        fed_on=payload.fed_on or today,
        feed_item_id=item.id,
        quantity_kg=payload.quantity_kg,
        cost=cost,
    )
    if payload.id is not None:
        entry.id = payload.id
    session.add(entry)
    await session.flush()
    await session.refresh(entry, ["feed_item"])
    return _entry_out(entry)
