"""Team membership, invitations, and farm settings."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.core.constants import STAFF_PERMISSIONS, FarmRole, MemberStatus


def _check_known_permissions(v: list[str]) -> list[str]:
    unknown = sorted(set(v) - set(STAFF_PERMISSIONS))
    if unknown:
        raise ValueError(f"Unknown permission(s): {', '.join(unknown)}")
    return v


class MemberOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    name: str
    phone: str
    role: FarmRole
    permissions: list[str]
    status: MemberStatus
    invited_at: datetime | None = None
    joined_at: datetime | None = None


class MemberUpdate(BaseModel):
    """Role is deliberately not editable here — a farm's ownership only ever
    changes through the last-active-owner-protected paths in permissions.py.
    """

    permissions: list[str] | None = None
    status: MemberStatus | None = None

    @field_validator("permissions")
    @classmethod
    def _known_permissions(cls, v: list[str] | None) -> list[str] | None:
        return None if v is None else _check_known_permissions(v)


class InvitationCreate(BaseModel):
    phone: str
    role: FarmRole = FarmRole.STAFF
    permissions: list[str] = Field(default_factory=list)

    @field_validator("permissions")
    @classmethod
    def _known_permissions(cls, v: list[str]) -> list[str]:
        return _check_known_permissions(v)


class InvitationOut(BaseModel):
    id: uuid.UUID
    phone: str
    role: FarmRole
    permissions: list[str]
    token: str
    invite_url: str
    expires_at: datetime
    accepted_at: datetime | None = None


class FarmSettingsOut(BaseModel):
    id: uuid.UUID
    name: str
    district: str | None = None
    upazila: str | None = None
    tag_prefix: str
    plan_code: str
    plan_name: str
    max_members: int
    member_count: int
    max_animals: int | None = None
    animal_count: int
    settings: dict


class FarmSettingsUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    district: str | None = Field(default=None, max_length=80)
    upazila: str | None = Field(default=None, max_length=80)
    tag_prefix: str | None = Field(default=None, min_length=1, max_length=10)
    settings: dict | None = None

    @field_validator("tag_prefix")
    @classmethod
    def _normalise_tag_prefix(cls, v: str | None) -> str | None:
        return v.strip().upper() if v else v
