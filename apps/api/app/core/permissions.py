"""Where every access-control decision lives.

Two independent axes: `users.platform_role` (user | super_admin) gates
/admin; `farm_members.role` (owner | staff) + `.permissions` gates what a
member may do inside one farm. An owner implicitly holds every staff
permission — see STAFF_PERMISSIONS in app/core/constants.py for the full set.

FastAPI-facing dependency factories (require_permission, require_super_admin,
current_member) live in app/api/deps.py, which wraps these pure functions with
the actual request/session plumbing.
"""

from __future__ import annotations

import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import FarmRole, MemberStatus
from app.models.farm_member import FarmMember


def has_permission(member: FarmMember, permission: str) -> bool:
    """Owners hold every permission implicitly; staff only what's listed."""
    if member.role is FarmRole.OWNER:
        return True
    return permission in member.permissions


def is_active_member(member: FarmMember) -> bool:
    return member.status is MemberStatus.ACTIVE


async def count_active_owners(session: AsyncSession, farm_id: uuid.UUID) -> int:
    stmt = (
        select(func.count())
        .select_from(FarmMember)
        .where(
            FarmMember.farm_id == farm_id,
            FarmMember.role == FarmRole.OWNER,
            FarmMember.status == MemberStatus.ACTIVE,
        )
    )
    return (await session.execute(stmt)).scalar_one()


async def ensure_not_last_active_owner(session: AsyncSession, member: FarmMember) -> None:
    """Refuse a change that would leave a farm with no active owner.

    Call this before demoting, suspending, or removing an owner — a farm must
    always keep someone who can invite, remove staff, or edit farm settings.
    A member who isn't currently a counted active owner is never a threat to
    that invariant, so this is a no-op for anyone else.
    """
    if member.role is not FarmRole.OWNER or member.status is not MemberStatus.ACTIVE:
        return
    if await count_active_owners(session, member.farm_id) <= 1:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A farm must always have at least one active owner",
        )


def scoped_query(model, farm_id: uuid.UUID):
    """The one way a farm-scoped list query is built.

    Every list/get query for a farm-owned model should go through this
    instead of a bare select() with an inline `.where(Model.farm_id == ...)`
    — one place to audit, one place a missing filter would be obvious.
    """
    return select(model).where(model.farm_id == farm_id)
