"""The signed-in user's own profile, password, and the farms they belong to.

Separate from /auth/me (kept as-is for the existing sign-in flow): this is
the richer profile surface — photo, language, password change, and every farm
a user belongs to, not just the first one found.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, File, HTTPException, UploadFile
from sqlalchemy import select

from app.api.deps import SessionDep, UserDep
from app.core.constants import MemberStatus
from app.core.security import hash_password, verify_password
from app.models.farm_member import FarmMember
from app.models.user import User
from app.schemas.common import Message
from app.schemas.me import MeOut, MeUpdate, MyFarmOut, PasswordChange
from app.storage import get_storage

router = APIRouter(prefix="/me", tags=["me"])

ALLOWED_PHOTO_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
MAX_PHOTO_BYTES = 8 * 1024 * 1024


def _me_out(user: User) -> MeOut:
    storage = get_storage()
    return MeOut(
        id=user.id,
        phone=user.phone,
        name=user.name,
        display_name=user.display_name,
        photo_url=storage.url_for(user.photo_path) if user.photo_path else None,
        language=user.language,
        district=user.district,
        upazila=user.upazila,
        is_active=user.is_active,
        created_at=user.created_at,
    )


def _farm_out(member: FarmMember) -> MyFarmOut:
    return MyFarmOut(
        id=member.farm.id,
        name=member.farm.name,
        district=member.farm.district,
        upazila=member.farm.upazila,
        role=member.role,
        permissions=member.permissions,
        status=member.status,
    )


@router.get("", response_model=MeOut)
async def get_me(user: UserDep) -> MeOut:
    return _me_out(user)


@router.patch("", response_model=MeOut)
async def update_me(payload: MeUpdate, user: UserDep, session: SessionDep) -> MeOut:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    await session.flush()
    return _me_out(user)


@router.post("/password", response_model=Message)
async def change_password(payload: PasswordChange, user: UserDep, session: SessionDep) -> Message:
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is wrong")
    user.password_hash = hash_password(payload.new_password)
    await session.flush()
    return Message(detail="Password changed")


@router.post("/photo", response_model=MeOut)
async def upload_my_photo(
    user: UserDep, session: SessionDep, file: UploadFile = File(...)
) -> MeOut:
    suffix = ALLOWED_PHOTO_TYPES.get(file.content_type or "")
    if suffix is None:
        raise HTTPException(status_code=415, detail="Send a JPEG, PNG or WebP image")
    data = await file.read()
    if len(data) > MAX_PHOTO_BYTES:
        raise HTTPException(status_code=413, detail="Image is larger than 8 MB")

    storage = get_storage()
    if user.photo_path:
        await storage.delete(path=user.photo_path)
    stored = await storage.save(
        key=f"users/{user.id}/photo{suffix}", data=data, content_type=file.content_type or ""
    )
    user.photo_path = stored.path
    await session.flush()
    return _me_out(user)


@router.get("/farms", response_model=list[MyFarmOut])
async def list_my_farms(user: UserDep, session: SessionDep) -> list[MyFarmOut]:
    rows = (
        (
            await session.execute(
                select(FarmMember).where(
                    FarmMember.user_id == user.id, FarmMember.status == MemberStatus.ACTIVE
                )
            )
        )
        .scalars()
        .all()
    )
    return [_farm_out(m) for m in rows]


@router.post("/farms/{farm_id}/switch", response_model=MyFarmOut)
async def switch_farm(farm_id: uuid.UUID, user: UserDep, session: SessionDep) -> MyFarmOut:
    """Validates membership and touches last_active_at.

    The API itself is stateless about "the current farm" — the client keeps
    that in its own state and sends it as the X-Farm-Id header on every
    subsequent request (see app/api/deps.py:current_member). This endpoint is
    the pre-flight check the client calls before doing that.
    """
    member = (
        await session.execute(
            select(FarmMember).where(
                FarmMember.user_id == user.id,
                FarmMember.farm_id == farm_id,
                FarmMember.status == MemberStatus.ACTIVE,
            )
        )
    ).scalar_one_or_none()
    if member is None:
        raise HTTPException(status_code=404, detail="Not a member of this farm")
    user.last_active_at = datetime.now(UTC)
    await session.flush()
    return _farm_out(member)
