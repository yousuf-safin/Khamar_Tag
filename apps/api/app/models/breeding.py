"""Breeding as a history, not a single mutable status.

The current state is the newest row. Keeping the old ones means a buyer can see
that a cow has calved three times, which is most of what she is worth.
"""

import uuid
from datetime import date

from sqlalchemy import Date, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import BreedingState
from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.types import GUID, enum_column


class BreedingRecord(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "breeding_records"

    animal_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("animals.id", ondelete="CASCADE"), index=True, nullable=False
    )
    state: Mapped[BreedingState] = mapped_column(
        enum_column(BreedingState, name="breeding_state", length=10), nullable=False
    )
    mated_on: Mapped[date | None] = mapped_column(Date)
    # Written by services.breeding on save, so a query can sort by it.
    expected_delivery_on: Mapped[date | None] = mapped_column(Date, index=True)
    delivered_on: Mapped[date | None] = mapped_column(Date)
    offspring_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    animal: Mapped["Animal"] = relationship(back_populates="breeding_records")  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover
        return f"<BreedingRecord {self.state} mated={self.mated_on}>"
