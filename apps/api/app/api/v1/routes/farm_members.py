"""Team management: who's on a farm, their permissions, and inviting more.

Owner only in the UI (see the phase-2 brief), but gated here by the
`team.manage` permission, which an owner always holds implicitly — the same
flag can be granted to a staff member later without a route change.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select

from app.api.deps import SessionDep, UserDep, require_farm_member
from app.core import permissions as perm
from app.core.config import settings
from app.core.constants import INVITE_TOKEN_EXPIRE_DAYS, FarmRole, MemberStatus
from app.core.security import generate_invite_token
from app.models.farm_member import FarmMember
from app.models.invitation import Invitation
from app.schemas.team import InvitationCreate, InvitationOut, MemberOut, MemberUpdate

router = APIRouter(prefix="/farms/{farm_id}", tags=["team"])

RequireTeamManage = Annotated[FarmMember, Depends(require_farm_member(permission="team.manage"))]


def _member_out(member: FarmMember) -> MemberOut:
    return MemberOut(
        id=member.id,
        user_id=member.user_id,
        name=member.user.name,
        phone=member.user.phone,
        role=member.role,
        permissions=member.permissions,
        status=member.status,
        invited_at=member.invited_at,
        joined_at=member.joined_at,
    )


def _invitation_out(invitation: Invitation) -> InvitationOut:
    return InvitationOut(
        id=invitation.id,
        phone=invitation.phone,
        role=invitation.role,
        permissions=invitation.permissions,
        token=invitation.token,
        invite_url=f"{settings.public_base_url}/invite/{invitation.token}",
        expires_at=invitation.expires_at,
        accepted_at=invitation.accepted_at,
    )


@router.get("/members", response_model=list[MemberOut])
async def list_members(
    farm_id: uuid.UUID, session: SessionDep, _: RequireTeamManage
) -> list[MemberOut]:
    rows = (
        (await session.execute(select(FarmMember).where(FarmMember.farm_id == farm_id)))
        .scalars()
        .all()
    )
    return [_member_out(m) for m in rows]


@router.post("/invitations", response_model=InvitationOut, status_code=status.HTTP_201_CREATED)
async def create_invitation(
    farm_id: uuid.UUID,
    payload: InvitationCreate,
    session: SessionDep,
    user: UserDep,
    acting: RequireTeamManage,
) -> InvitationOut:
    # A staff inviter can never hand out a permission they don't hold
    # themselves, or invite a second owner.
    if acting.role is not FarmRole.OWNER:
        if payload.role is FarmRole.OWNER:
            raise HTTPException(status_code=403, detail="Only an owner can invite another owner")
        not_held = [p for p in payload.permissions if not perm.has_permission(acting, p)]
        if not_held:
            raise HTTPException(
                status_code=403,
                detail=f"You cannot grant permission(s) you don't hold: {', '.join(not_held)}",
            )

    # Seat limits are enforced at accept time, not send time — see
    # accept_invitation. Sending a fourth invite to a 3-seat plan is fine;
    # the fourth *acceptance* is what gets refused.
    now = datetime.now(UTC)
    invitation = Invitation(
        farm_id=farm_id,
        phone=payload.phone,
        role=payload.role,
        permissions=payload.permissions,
        token=generate_invite_token(),
        expires_at=now + timedelta(days=INVITE_TOKEN_EXPIRE_DAYS),
        created_by=user.id,
    )
    session.add(invitation)
    await session.flush()
    return _invitation_out(invitation)


@router.patch("/members/{member_id}", response_model=MemberOut)
async def update_member(
    farm_id: uuid.UUID,
    member_id: uuid.UUID,
    payload: MemberUpdate,
    session: SessionDep,
    acting: RequireTeamManage,
) -> MemberOut:
    target = (
        await session.execute(
            select(FarmMember).where(FarmMember.id == member_id, FarmMember.farm_id == farm_id)
        )
    ).scalar_one_or_none()
    if target is None:
        raise HTTPException(status_code=404, detail="No such team member on this farm")

    data = payload.model_dump(exclude_unset=True)

    if "permissions" in data and acting.role is not FarmRole.OWNER:
        not_held = [p for p in data["permissions"] if not perm.has_permission(acting, p)]
        if not_held:
            raise HTTPException(
                status_code=403,
                detail=f"You cannot grant permission(s) you don't hold: {', '.join(not_held)}",
            )

    if data.get("status") in (MemberStatus.SUSPENDED, MemberStatus.INVITED):
        await perm.ensure_not_last_active_owner(session, target)

    for field, value in data.items():
        setattr(target, field, value)
    await session.flush()
    return _member_out(target)


@router.delete("/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(
    farm_id: uuid.UUID, member_id: uuid.UUID, session: SessionDep, _: RequireTeamManage
) -> None:
    target = (
        await session.execute(
            select(FarmMember).where(FarmMember.id == member_id, FarmMember.farm_id == farm_id)
        )
    ).scalar_one_or_none()
    if target is None:
        raise HTTPException(status_code=404, detail="No such team member on this farm")

    await perm.ensure_not_last_active_owner(session, target)
    await session.delete(target)
    await session.flush()
