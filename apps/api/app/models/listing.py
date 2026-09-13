"""Putting an animal on the sell page, and what happened when it went.

The asking price lives here rather than on the animal so that delisting and
relisting at a different price leaves a trail.
"""

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import ListingStatus
from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.types import GUID, Money, enum_column


class Listing(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "listings"

    animal_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("animals.id", ondelete="CASCADE"), index=True, nullable=False
    )
    asking_price: Mapped[Decimal] = mapped_column(Money(), nullable=False)
    listed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    delisted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[ListingStatus] = mapped_column(
        enum_column(ListingStatus, name="listing_status", length=10),
        default=ListingStatus.ACTIVE,
        nullable=False,
        index=True,
    )

    animal: Mapped["Animal"] = relationship(back_populates="listings")  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Listing {self.asking_price} {self.status}>"


class Sale(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "sales"

    animal_id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        ForeignKey("animals.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    sold_on: Mapped[date] = mapped_column(Date, nullable=False)
    sale_price: Mapped[Decimal] = mapped_column(Money(), nullable=False)
    buyer_name: Mapped[str | None] = mapped_column(String(120))
    buyer_phone: Mapped[str | None] = mapped_column(String(20))

    animal: Mapped["Animal"] = relationship(back_populates="sale")  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Sale {self.sold_on} {self.sale_price}>"
