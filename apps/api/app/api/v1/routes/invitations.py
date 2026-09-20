"""Accepting an invitation. The seat limit is enforced here, at accept time —
not when the invite was sent — so an owner can invite freely and only finds
out a seat is actually needed when someone takes it.
"""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select

from app.api.deps import SessionDep, UserDep
from app.core.constants import MemberStatus
from app.models.farm_member import FarmMember
from app.models.invitation import Invitation
from app.models.plan import Plan
from app.schemas.me import MyFarmOut

router = APIRouter(prefix="/invitations", tags=["team"])


def _as_utc(value: datetime) -> datetime:
    """SQLite hands back a naive datetime even for a DateTime(timezone=True)
    column; a freshly-created one is aware. Normalise before comparing."""
    return value if value.tzinfo else value.replace(tzinfo=UTC)


@router.post("/{token}/accept", response_model=MyFarmOut)
async def accept_invitation(token: str, user: UserDep, session: SessionDep) -> MyFarmOut:
    invitation = (
        await session.execute(select(Invitation).where(Invitation.token == token))
    ).scalar_one_or_none()
    if invitation is None:
        raise HTTPException(status_code=404, detail="Invitation not found")
    if invitation.accepted_at is not None:
        raise HTTPException(status_code=409, detail="This invitation was already accepted")
    if _as_utc(invitation.expires_at) < datetime.now(UTC):
        raise HTTPException(status_code=410, detail="This invitation has expired")
    if invitation.phone != user.phone:
        # Not "wrong invitation" — the whole point is not to confirm the
        # token is otherwise valid to someone it wasn't sent to.
        raise HTTPException(
            status_code=403, detail="This invitation was sent to another phone number"
        )

    plan = (
        await session.execute(select(Plan).where(Plan.code == invitation.farm.plan_code))
    ).scalar_one()
    active_count = (
        await session.execute(
            select(func.count())
            .select_from(FarmMember)
            .where(
                FarmMember.farm_id == invitation.farm_id,
                FarmMember.status == MemberStatus.ACTIVE,
            )
        )
    ).scalar_one()
    if active_count >= plan.max_members:
        raise HTTPException(
            status_code=409,
            detail=(
                f"{invitation.farm.name} is on the {plan.name} plan, which allows "
                f"{plan.max_members} members. It's full."
            ),
        )

    existing = (
        await session.execute(
            select(FarmMember).where(
                FarmMember.farm_id == invitation.farm_id, FarmMember.user_id == user.id
            )
        )
    ).scalar_one_or_none()

    now = datetime.now(UTC)
    if existing is not None:
        existing.role = invitation.role
        existing.permissions = invitation.permissions
        existing.status = MemberStatus.ACTIVE
        existing.joined_at = now
        member = existing
    else:
        member = FarmMember(
            farm_id=invitation.farm_id,
            user_id=user.id,
            role=invitation.role,
            permissions=invitation.permissions,
            status=MemberStatus.ACTIVE,
            invited_by=invitation.created_by,
            invited_at=invitation.created_at,
            joined_at=now,
        )
        session.add(member)

    invitation.accepted_at = now
    await session.flush()
    await session.refresh(member, ["farm"])

    return MyFarmOut(
        id=member.farm.id,
        name=member.farm.name,
        district=member.farm.district,
        upazila=member.farm.upazila,
        role=member.role,
        permissions=member.permissions,
        status=member.status,
    )
