"""One farm per farmer for now. The column exists so a second one costs nothing."""

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.types import GUID

if TYPE_CHECKING:
    from app.models.animal import Animal
    from app.models.feed import FeedItem
    from app.models.user import User


class Farm(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "farms"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    district: Mapped[str | None] = mapped_column(String(80))
    upazila: Mapped[str | None] = mapped_column(String(80))

    owner: Mapped["User"] = relationship(back_populates="farms", lazy="selectin")
    animals: Mapped[list["Animal"]] = relationship(
        back_populates="farm", cascade="all, delete-orphan"
    )
    feed_items: Mapped[list["FeedItem"]] = relationship(
        back_populates="farm", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Farm {self.name}>"
