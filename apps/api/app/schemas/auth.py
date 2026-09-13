"""Phone + password. No auth provider, by design — see ARCHITECTURE.md."""

from __future__ import annotations

import re
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

# 01XXXXXXXXX, optionally written +8801XXXXXXXXX or 8801XXXXXXXXX.
BD_PHONE = re.compile(r"^(?:\+?88)?(01[3-9]\d{8})$")


def normalise_phone(value: str) -> str:
    """Store one canonical form so a farmer can log in however they type it."""
    cleaned = re.sub(r"[\s-]", "", value or "")
    match = BD_PHONE.match(cleaned)
    if not match:
        raise ValueError("Enter a Bangladeshi mobile number, e.g. 01712345678")
    return match.group(1)


class RegisterRequest(BaseModel):
    phone: str
    password: str = Field(min_length=6, max_length=128)
    name: str = Field(min_length=1, max_length=120)
    farm_name: str | None = Field(default=None, max_length=120)
    district: str | None = Field(default=None, max_length=80)
    upazila: str | None = Field(default=None, max_length=80)

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        return normalise_phone(v)


class LoginRequest(BaseModel):
    phone: str
    password: str

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        return normalise_phone(v)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class FarmOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    district: str | None = None
    upazila: str | None = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    phone: str
    name: str
    district: str | None = None
    upazila: str | None = None
    is_active: bool


class MeResponse(BaseModel):
    user: UserOut
    farm: FarmOut | None = None
