"""The signed-in user's own profile, password, and the farms they belong to."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.core.constants import FarmRole, Language, MemberStatus


class MeOut(BaseModel):
    id: uuid.UUID
    phone: str
    name: str
    display_name: str | None = None
    photo_url: str | None = None
    language: Language
    district: str | None = None
    upazila: str | None = None
    is_active: bool
    created_at: datetime


class MeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    display_name: str | None = Field(default=None, max_length=120)
    district: str | None = Field(default=None, max_length=80)
    upazila: str | None = Field(default=None, max_length=80)
    language: Language | None = None


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=6, max_length=128)


class MyFarmOut(BaseModel):
    id: uuid.UUID
    name: str
    district: str | None = None
    upazila: str | None = None
    role: FarmRole
    permissions: list[str]
    status: MemberStatus
