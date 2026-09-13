"""Request dependencies: the session, the caller, and the caller's farm.

`current_farm` is what keeps one farmer out of another's records — every query
in the route modules filters on the farm it returns, never on a client-supplied
farm id.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.security import decode_access_token
from app.models.farm import Farm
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


async def current_farm(session: SessionDep, user: UserDep) -> Farm:
    farm = (
        await session.execute(select(Farm).where(Farm.owner_id == user.id).limit(1))
    ).scalar_one_or_none()
    if farm is None:
        raise HTTPException(status_code=404, detail="This account has no farm yet")
    return farm


FarmDep = Annotated[Farm, Depends(current_farm)]


def today() -> date:
    """One place to freeze 'now' — the test suite overrides this dependency."""
    return date.today()


TodayDep = Annotated[date, Depends(today)]
