"""A farm must always keep at least one active owner.

There's no team-management endpoint yet (that's phase 2 step 3), so this
tests the guard function directly — step 3's remove/demote/suspend-member
endpoints call it before writing.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.core import permissions
from app.core.constants import FarmRole, MemberStatus
from app.models.farm_member import FarmMember


async def _the_owner_row(session) -> FarmMember:
    return (
        await session.execute(select(FarmMember).where(FarmMember.role == FarmRole.OWNER))
    ).scalar_one()


async def test_the_sole_owner_cannot_be_demoted_or_removed(session, registered):
    owner = await _the_owner_row(session)

    with pytest.raises(HTTPException) as exc_info:
        await permissions.ensure_not_last_active_owner(session, owner)
    assert exc_info.value.status_code == 409


async def test_a_second_active_owner_frees_the_first(session, registered):
    owner = await _the_owner_row(session)

    session.add(
        FarmMember(
            farm_id=owner.farm_id,
            user_id=uuid.uuid4(),  # stands in for a second real user
            role=FarmRole.OWNER,
            status=MemberStatus.ACTIVE,
            joined_at=datetime.now(UTC),
        )
    )
    await session.commit()

    # No exception now that someone else can hold the fort.
    await permissions.ensure_not_last_active_owner(session, owner)


async def test_a_staff_member_is_never_blocked_by_the_guard(session, registered):
    """The guard only protects owners — removing staff is always fine."""
    owner = await _the_owner_row(session)

    staff = FarmMember(
        farm_id=owner.farm_id,
        user_id=uuid.uuid4(),
        role=FarmRole.STAFF,
        status=MemberStatus.ACTIVE,
        joined_at=datetime.now(UTC),
    )
    session.add(staff)
    await session.commit()

    await permissions.ensure_not_last_active_owner(session, staff)
