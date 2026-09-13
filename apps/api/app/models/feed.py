"""Feed catalogue, its price history, and what was actually fed.

Two rules matter here. The catalogue is per farm, because bazar rates differ by
district and change week to week. And `FeedEntry.cost` is a snapshot written at
entry time — changing today's price must never rewrite last month's spending.
"""

import uuid
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.types import GUID, Money, Quantity

if TYPE_CHECKING:
    from app.models.farm import Farm


class FeedItem(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "feed_items"

    farm_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("farms.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name_en: Mapped[str] = mapped_column(String(80), nullable=False)
    name_bn: Mapped[str | None] = mapped_column(String(80))
    price_per_kg: Mapped[Decimal] = mapped_column(Money(), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    farm: Mapped["Farm"] = relationship(back_populates="feed_items")
    price_history: Mapped[list["FeedPriceHistory"]] = relationship(
        back_populates="feed_item",
        cascade="all, delete-orphan",
        order_by="FeedPriceHistory.effective_from.desc()",
    )
    entries: Mapped[list["FeedEntry"]] = relationship(back_populates="feed_item")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<FeedItem {self.name_en} @{self.price_per_kg}>"


class FeedPriceHistory(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "feed_price_history"

    feed_item_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("feed_items.id", ondelete="CASCADE"), index=True, nullable=False
    )
    price_per_kg: Mapped[Decimal] = mapped_column(Money(), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)

    feed_item: Mapped["FeedItem"] = relationship(back_populates="price_history")


class FeedEntry(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "feed_entries"

    animal_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("animals.id", ondelete="CASCADE"), index=True, nullable=False
    )
    fed_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    feed_item_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("feed_items.id", ondelete="SET NULL"), index=True
    )
    quantity_kg: Mapped[Decimal] = mapped_column(Quantity(), nullable=False)
    # Snapshot: quantity x the price on the day. Never recomputed.
    cost: Mapped[Decimal] = mapped_column(Money(), nullable=False)

    animal: Mapped["Animal"] = relationship(back_populates="feed_entries")  # noqa: F821
    feed_item: Mapped["FeedItem | None"] = relationship(back_populates="entries", lazy="selectin")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<FeedEntry {self.fed_on} {self.quantity_kg}kg {self.cost}>"
