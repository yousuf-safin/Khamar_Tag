"""Weigh-ins. The buyer page is built almost entirely out of these."""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.types import GUID, Quantity


class WeightEntry(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "weight_entries"

    animal_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("animals.id", ondelete="CASCADE"), index=True, nullable=False
    )
    recorded_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    weight_kg: Mapped[Decimal] = mapped_column(Quantity(), nullable=False)
    note: Mapped[str | None] = mapped_column(String(240))

    animal: Mapped["Animal"] = relationship(back_populates="weights")  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover
        return f"<WeightEntry {self.recorded_on} {self.weight_kg}kg>"
