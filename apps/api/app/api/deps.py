"""Request dependencies: the session, the caller, the caller's farm and role.

`current_member` is what keeps one farmer out of another's records — every
farm-scoped route depends on it (directly or via `FarmDep`/`current_farm`),
and every query in the route modules filters on the farm it returns, never on
a client-supplied farm id. A user with more than one farm picks which one via
the `X-Farm-Id` header (set by POST /me/farms/{id}/switch client-side); with
exactly one farm — true of every account today, since team invitations don't
exist until phase 2 step 3 — no header is needed at all.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import permissions
from app.core.constants import FarmRole, MemberStatus, PlatformRole
from app.core.database import get_session
from app.core.security import decode_access_token
from app.models.farm import Farm
from app.models.farm_member import FarmMember
from app.models.user import User

bearer = HTTPBearer(auto_error=False)

SessionDep = Annotated[AsyncSession, Depends(get_session)]

CREDENTIALS_ERROR = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Not signed in",
    headers={"WWW-Authenticate": "Bearer"},
)


async def current_user(
    session: SessionDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)] = None,
) -> User:
    if credentials is None or not credentials.credentials:
        raise CREDENTIALS_ERROR

    claims = decode_access_token(credentials.credentials)
    if not claims or "sub" not in claims:
        raise CREDENTIALS_ERROR

    try:
        user_id = uuid.UUID(str(claims["sub"]))
    except ValueError as exc:
        raise CREDENTIALS_ERROR from exc

    user = await session.get(User, user_id)
    if user is None or not user.is_active:
        raise CREDENTIALS_ERROR
    return user


UserDep = Annotated[User, Depends(current_user)]

#: Marks a dependency callable as resolving farm membership, so
#: tests/test_route_scoping.py can recognise both current_member (resolved
#: implicitly, no farm_id in the path) and require_farm_member (a fresh
#: closure per call, farm_id from the path) as the same guarantee.
FARM_SCOPED_MARKER = "__farm_scoped__"


async def current_member(
    session: SessionDep,
    user: UserDep,
    x_farm_id: Annotated[str | None, Header(alias="X-Farm-Id")] = None,
) -> FarmMember:
    stmt = select(FarmMember).where(
        FarmMember.user_id == user.id, FarmMember.status == MemberStatus.ACTIVE
    )

    if x_farm_id is not None:
        try:
            farm_id = uuid.UUID(x_farm_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="X-Farm-Id must be a UUID") from exc
        member = (
            await session.execute(stmt.where(FarmMember.farm_id == farm_id))
        ).scalar_one_or_none()
        if member is None:
            raise HTTPException(status_code=404, detail="Not a member of this farm")
        return member

    members = (await session.execute(stmt)).scalars().all()
    if not members:
        raise HTTPException(status_code=404, detail="This account has no farm yet")
    if len(members) > 1:
        raise HTTPException(
            status_code=400,
            detail="You belong to more than one farm — send an X-Farm-Id header",
        )
    return members[0]


setattr(current_member, FARM_SCOPED_MARKER, True)

FarmMemberDep = Annotated[FarmMember, Depends(current_member)]


async def current_farm(member: FarmMemberDep) -> Farm:
    return member.farm


FarmDep = Annotated[Farm, Depends(current_farm)]


def require_permission(permission: str):
    """A route dependency: the current member must hold this permission.

    An owner passes automatically (see permissions.has_permission). Use this
    for a write action; a plain GET stays open to any active member and gates
    individual fields (e.g. finance.view) in the presenter instead.
    """

    async def _check(member: FarmMemberDep) -> None:
        if not permissions.has_permission(member, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail=f"Missing permission: {permission}"
            )

    return _check


# Named per-permission dependencies, one per staff capability that gates a
# write route today — the same style as FarmDep/SessionDep/TodayDep, so a
# route just adds `_: RequireAnimalCreate` rather than spelling out
# Depends(require_permission(...)) inline at every call site.
RequireAnimalCreate = Annotated[None, Depends(require_permission("animal.create"))]
RequireAnimalEdit = Annotated[None, Depends(require_permission("animal.edit"))]
RequireAnimalArchive = Annotated[None, Depends(require_permission("animal.archive"))]
RequireWeightLog = Annotated[None, Depends(require_permission("weight.log"))]
RequireFeedLog = Annotated[None, Depends(require_permission("feed.log"))]
RequireProductionLog = Annotated[None, Depends(require_permission("production.log"))]
RequireHealthLog = Annotated[None, Depends(require_permission("health.log"))]
RequirePhotoUpload = Annotated[None, Depends(require_permission("photo.upload"))]
RequireListingManage = Annotated[None, Depends(require_permission("listing.manage"))]
RequireFeedPriceEdit = Annotated[None, Depends(require_permission("feed_price.edit"))]
# /reports/summary is entirely financial (the Money screen) — gated outright
# rather than field-by-field like the mixed animal detail payload.
RequireFinanceView = Annotated[None, Depends(require_permission("finance.view"))]


async def can_view_finance(member: FarmMemberDep) -> bool:
    """Never a 403 — a GET stays open to any active member. Routes pass this
    into the presenter, which nulls purchase price, cost fields and the
    profit tab for a member who fails it, rather than blocking the request.
    """
    return permissions.has_permission(member, "finance.view")


CanViewFinanceDep = Annotated[bool, Depends(can_view_finance)]


async def require_super_admin(user: UserDep) -> User:
    if user.platform_role is not PlatformRole.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Super admin access required"
        )
    return user


SuperAdminDep = Annotated[User, Depends(require_super_admin)]


def require_farm_member(farm_id_param: str = "farm_id", *, permission: str | None = None):
    """For a route that names the farm in its path (e.g. /farms/{id}/members).

    Most of the farmer-facing API resolves its farm implicitly via
    `FarmDep`/`current_member` (see the module docstring); this is for step
    3's routes that instead take farm_id explicitly in the URL — team
    management, invitations, farm settings. Pass `permission` to also require
    it (an owner always passes); omit it to only require active membership.
    """

    async def _check(request: Request, session: SessionDep, user: UserDep) -> FarmMember:
        raw = request.path_params.get(farm_id_param)
        try:
            farm_id = uuid.UUID(str(raw))
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=400, detail="Invalid or missing farm id") from exc
        stmt = select(FarmMember).where(
            FarmMember.user_id == user.id,
            FarmMember.farm_id == farm_id,
            FarmMember.status == MemberStatus.ACTIVE,
        )
        member = (await session.execute(stmt)).scalar_one_or_none()
        if member is None:
            raise HTTPException(status_code=404, detail="Not a member of this farm")
        if permission is not None and not permissions.has_permission(member, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail=f"Missing permission: {permission}"
            )
        return member

    setattr(_check, FARM_SCOPED_MARKER, True)
    return _check


async def require_owner(member: FarmMemberDep) -> FarmMember:
    """For an action even a fully-permissioned staff member never gets —
    editing a tag, today. Distinct from require_farm_member(permission=...):
    there is no staff permission flag that substitutes for being the owner.
    """
    if member.role is not FarmRole.OWNER:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Owner only")
    return member


RequireOwner = Annotated[FarmMember, Depends(require_owner)]


def today() -> date:
    """One place to freeze 'now' — the test suite overrides this dependency."""
    return date.today()


TodayDep = Annotated[date, Depends(today)]
