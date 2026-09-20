"""One farm per farmer for now. The column exists so a second one costs nothing."""

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import JSON, Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.types import GUID

if TYPE_CHECKING:
    from app.models.animal import Animal
    from app.models.farm_member import FarmMember
    from app.models.feed import FeedItem
    from app.models.user import User


class Farm(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "farms"

    # Who created the farm and what account deletion cascades from. Access
    # control itself goes through `members` (farm_members), not this column —
    # see app/core/permissions.py.
    owner_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    district: Mapped[str | None] = mapped_column(String(80))
    upazila: Mapped[str | None] = mapped_column(String(80))
    # Suggested from the farm name at creation (see services/tagging.py),
    # editable under farm settings. Changing it never rewrites past tags.
    tag_prefix: Mapped[str] = mapped_column(String(10), nullable=False)
    plan_code: Mapped[str] = mapped_column(
        String(20), ForeignKey("plans.code"), default="basic", nullable=False
    )
    settings: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    owner: Mapped["User"] = relationship(back_populates="farms", lazy="selectin")
    members: Mapped[list["FarmMember"]] = relationship(
        back_populates="farm",
        foreign_keys="FarmMember.farm_id",
        cascade="all, delete-orphan",
    )
    animals: Mapped[list["Animal"]] = relationship(
        back_populates="farm", cascade="all, delete-orphan"
    )
    feed_items: Mapped[list["FeedItem"]] = relationship(
        back_populates="farm", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Farm {self.name}>"
