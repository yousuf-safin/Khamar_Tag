"""The Money screen and the due list on the herd screen."""

from __future__ import annotations

from fastapi import APIRouter, Query

from app.api.deps import CanViewFinanceDep, FarmDep, RequireFinanceView, SessionDep, TodayDep
from app.api.v1 import loaders, presenters
from app.core.constants import DEFAULT_REPORT_DAYS, ProductionKind
from app.core.permissions import scoped_query
from app.models.feed import FeedItem
from app.schemas.reports import (
    AlertsResponse,
    FeedPriceLine,
    HerdStats,
    SummaryResponse,
)
from app.services import costing, reporting

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/summary", response_model=SummaryResponse)
async def summary(
    session: SessionDep,
    farm: FarmDep,
    today: TodayDep,
    _: RequireFinanceView,
    days: int = Query(default=DEFAULT_REPORT_DAYS, ge=1, le=365),
) -> SummaryResponse:
    animals = await loaders.list_animals(session, farm)
    result = reporting.farm_summary(animals, today, days)

    prices = (
        (
            await session.execute(
                scoped_query(FeedItem, farm.id)
                .where(FeedItem.is_active.is_(True))
                .order_by(FeedItem.name_en)
            )
        )
        .scalars()
        .all()
    )

    return SummaryResponse(
        days=result.days,
        as_of=today,
        animal_count=result.animal_count,
        feed_cost=result.feed_cost,
        medicine_cost=result.medicine_cost,
        income=result.income,
        net=result.net,
        milk_litres=result.milk_litres,
        egg_count=result.egg_count,
        feed_share_percent=result.feed_share_percent,
        per_animal=[presenters.animal_line(s) for s in result.per_animal],
        feed_prices=[
            FeedPriceLine(
                id=p.id, name_en=p.name_en, name_bn=p.name_bn, price_per_kg=p.price_per_kg
            )
            for p in prices
        ],
    )


@router.get("/alerts", response_model=AlertsResponse)
async def alerts(session: SessionDep, farm: FarmDep, today: TodayDep) -> AlertsResponse:
    animals = await loaders.list_animals(session, farm)
    found = reporting.farm_alerts(animals, today)
    return AlertsResponse(
        as_of=today, count=len(found), alerts=[presenters.alert_out(a) for a in found]
    )


@router.get("/herd-stats", response_model=HerdStats)
async def herd_stats(
    session: SessionDep, farm: FarmDep, today: TodayDep, can_view_finance: CanViewFinanceDep
) -> HerdStats:
    """The four tiles: animals, feed today, milk today, eggs today."""
    animals = await loaders.list_animals(session, farm)

    feed_today = costing.money(
        sum(
            (costing.feed_cost_per_day(reporting.feed_charges(a), today) for a in animals),
            costing.ZERO,
        )
    )
    milk = costing.ZERO
    eggs = costing.ZERO
    for animal in animals:
        per_day = costing.production_per_day(reporting.production_records(animal), today)
        kind = animal.species.production_kind
        if kind is ProductionKind.EGG:
            eggs += per_day
        elif kind is ProductionKind.MILK:
            milk += per_day

    return HerdStats(
        animal_count=len(animals),
        feed_cost_today=feed_today if can_view_finance else None,
        milk_litres_today=milk,
        egg_count_today=eggs,
    )
