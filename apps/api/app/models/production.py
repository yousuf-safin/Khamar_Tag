"""Milk in litres, eggs in whole birds' worth.

One row per animal per day per kind — the unique constraint means "add today's
milk" twice overwrites rather than double-counts, which is what a farmer
correcting a typo expects. `unit_price` is a snapshot for the same reason feed
cost is.
"""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import ProductionKind
from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.types import GUID, Money, Quantity, enum_column


class ProductionEntry(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "production_entries"
    __table_args__ = (
        UniqueConstraint(
            "animal_id", "recorded_on", "kind", name="uq_production_entries_animal_day_kind"
        ),
    )

    animal_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("animals.id", ondelete="CASCADE"), index=True, nullable=False
    )
    recorded_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    kind: Mapped[ProductionKind] = mapped_column(
        enum_column(ProductionKind, name="production_kind", length=8), nullable=False
    )
    # Litres for milk, a count for eggs.
    quantity: Mapped[Decimal] = mapped_column(Quantity(), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Money(), nullable=False)

    animal: Mapped["Animal"] = relationship(back_populates="production")  # noqa: F821

    @property
    def value(self) -> Decimal:
        return (self.quantity * self.unit_price).quantize(Decimal("0.01"))

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ProductionEntry {self.recorded_on} {self.kind} {self.quantity}>"
