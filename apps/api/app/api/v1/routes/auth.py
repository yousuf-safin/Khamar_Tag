"""Register, log in, and 'who am I'.

Registering creates the user, the farm and the farm's own copy of the feed
catalogue in one transaction — a farm with no feed prices cannot log feed, and
a farmer should never have to set that up by hand.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import SessionDep, UserDep
from app.core.config import settings
from app.core.constants import DEFAULT_FEED_CATALOGUE, FarmRole, MemberStatus
from app.core.security import create_access_token, hash_password, verify_password
from app.models.farm import Farm
from app.models.farm_member import FarmMember
from app.models.feed import FeedItem, FeedPriceHistory
from app.models.user import User
from app.schemas.auth import (
    FarmOut,
    LoginRequest,
    MeResponse,
    RegisterRequest,
    TokenResponse,
    UserOut,
)
from app.services.tagging import suggest_tag_prefix

router = APIRouter(prefix="/auth", tags=["auth"])


def seed_feed_catalogue(farm: Farm, on: date) -> list[FeedItem]:
    """Each farm gets its own rows so it can edit its own bazar rates."""
    items = []
    for name_en, name_bn, price in DEFAULT_FEED_CATALOGUE:
        item = FeedItem(farm=farm, name_en=name_en, name_bn=name_bn, price_per_kg=price)
        item.price_history.append(FeedPriceHistory(price_per_kg=price, effective_from=on))
        items.append(item)
    return items


def _token(user: User) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        expires_in=settings.jwt_expire_minutes * 60,
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, session: SessionDep) -> TokenResponse:
    existing = (
        await session.execute(select(User).where(User.phone == payload.phone))
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(status_code=409, detail="That phone number is already registered")

    user = User(
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        name=payload.name,
        district=payload.district,
        upazila=payload.upazila,
    )
    farm_name = payload.farm_name or f"{payload.name}'s farm"
    farm = Farm(
        owner=user,
        name=farm_name,
        district=payload.district,
        upazila=payload.upazila,
        tag_prefix=suggest_tag_prefix(farm_name),
    )
    now = datetime.now(UTC)
    farm.members.append(
        FarmMember(
            user=user,
            role=FarmRole.OWNER,
            status=MemberStatus.ACTIVE,
            joined_at=now,
        )
    )
    session.add(user)
    session.add(farm)
    for item in seed_feed_catalogue(farm, date.today()):
        session.add(item)

    await session.flush()
    return _token(user)


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, session: SessionDep) -> TokenResponse:
    user = (
        await session.execute(select(User).where(User.phone == payload.phone))
    ).scalar_one_or_none()
    # Same message either way — do not confirm which numbers are registered.
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Wrong phone number or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="This account is disabled")
    return _token(user)


@router.get("/me", response_model=MeResponse)
async def me(user: UserDep, session: SessionDep) -> MeResponse:
    # Any active membership, not just ownership — a staff member should see
    # the farm they work on here too. A user with more than one active farm
    # gets the first found; GET /me/farms (step 3) lists all of them.
    member = (
        await session.execute(
            select(FarmMember)
            .where(FarmMember.user_id == user.id, FarmMember.status == MemberStatus.ACTIVE)
            .limit(1)
        )
    ).scalar_one_or_none()
    return MeResponse(
        user=UserOut.model_validate(user),
        farm=FarmOut.model_validate(member.farm) if member else None,
    )
