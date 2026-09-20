"""The farmer's login. Phone number, not email — that is what people have."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import Language, PlatformRole
from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.types import enum_column

if TYPE_CHECKING:
    from app.models.farm import Farm


class User(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "users"

    phone: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    # What's shown instead of `name` when set — a nickname, not a legal name.
    display_name: Mapped[str | None] = mapped_column(String(120))
    photo_path: Mapped[str | None] = mapped_column(String(512))
    language: Mapped[Language] = mapped_column(
        enum_column(Language, name="language", length=4), default=Language.BN, nullable=False
    )
    district: Mapped[str | None] = mapped_column(String(80))
    upazila: Mapped[str | None] = mapped_column(String(80))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_active_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Only a super_admin reaches /admin. Unrelated to farm role (owner/staff),
    # which lives on farm_members.
    platform_role: Mapped[PlatformRole] = mapped_column(
        enum_column(PlatformRole, name="platform_role", length=20),
        default=PlatformRole.USER,
        nullable=False,
    )

    farms: Mapped[list["Farm"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan", lazy="selectin"
    )

    def __repr__(self) -> str:  # pragma: no cover - debugging only
        return f"<User {self.phone}>"
