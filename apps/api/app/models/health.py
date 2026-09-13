"""Vaccines, deworming, treatment, checkups.

`next_due_on` is the only field the alert service reads; the prototype parsed
it out of a free-text note, which is exactly the thing a real schema fixes.
"""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import HealthKind
from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.types import GUID, Money, enum_column


class HealthRecord(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "health_records"

    animal_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("animals.id", ondelete="CASCADE"), index=True, nullable=False
    )
    occurred_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    kind: Mapped[HealthKind] = mapped_column(
        enum_column(HealthKind, name="health_kind", length=12), nullable=False
    )
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    cost: Mapped[Decimal | None] = mapped_column(Money())
    next_due_on: Mapped[date | None] = mapped_column(Date, index=True)

    animal: Mapped["Animal"] = relationship(back_populates="health_records")  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover
        return f"<HealthRecord {self.occurred_on} {self.kind}: {self.title}>"
