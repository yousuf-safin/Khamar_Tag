"""Farm name, district, tag prefix, plan and seat usage. Owner only."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select

from app.api.deps import SessionDep, require_farm_member
from app.core.permissions import scoped_query
from app.models.animal import Animal
from app.models.farm_member import FarmMember
from app.models.plan import Plan
from app.schemas.team import FarmSettingsOut, FarmSettingsUpdate

router = APIRouter(prefix="/farms/{farm_id}", tags=["farm-settings"])

RequireFarmSettings = Annotated[
    FarmMember, Depends(require_farm_member(permission="farm.settings"))
]


async def _settings_out(session: SessionDep, member: FarmMember) -> FarmSettingsOut:
    farm = member.farm
    plan = (await session.execute(select(Plan).where(Plan.code == farm.plan_code))).scalar_one()
    member_count = (
        await session.execute(
            select(func.count())
            .select_from(FarmMember)
            .where(FarmMember.farm_id == farm.id, FarmMember.status == "active")
        )
    ).scalar_one()
    animal_count_stmt = select(func.count()).select_from(scoped_query(Animal, farm.id).subquery())
    animal_count = (await session.execute(animal_count_stmt)).scalar_one()

    return FarmSettingsOut(
        id=farm.id,
        name=farm.name,
        district=farm.district,
        upazila=farm.upazila,
        tag_prefix=farm.tag_prefix,
        plan_code=plan.code,
        plan_name=plan.name,
        max_members=plan.max_members,
        member_count=member_count,
        max_animals=plan.max_animals,
        animal_count=animal_count,
        settings=farm.settings,
    )


@router.get("/settings", response_model=FarmSettingsOut)
async def get_farm_settings(
    farm_id: uuid.UUID, session: SessionDep, member: RequireFarmSettings
) -> FarmSettingsOut:
    return await _settings_out(session, member)


@router.patch("/settings", response_model=FarmSettingsOut)
async def update_farm_settings(
    farm_id: uuid.UUID,
    payload: FarmSettingsUpdate,
    session: SessionDep,
    member: RequireFarmSettings,
) -> FarmSettingsOut:
    farm = member.farm
    data = payload.model_dump(exclude_unset=True)
    if "settings" in data:
        new_settings = data.pop("settings")
        if new_settings is not None:
            # Merge rather than replace — the settings bag can grow over
            # time without every PATCH needing to resend everything in it.
            farm.settings = {**farm.settings, **new_settings}
    for field, value in data.items():
        setattr(farm, field, value)
    await session.flush()
    return await _settings_out(session, member)
