"""A breed suggestion for a species. Farmers may still type a free-text breed
that is not in here — see `animals.breed`.
"""

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.types import GUID

if TYPE_CHECKING:
    from app.models.species import Species


class Breed(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "breeds"
    __table_args__ = (
        UniqueConstraint("species_id", "name_en", name="uq_breeds_species_id_name_en"),
    )

    species_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("species.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name_en: Mapped[str] = mapped_column(String(80), nullable=False)
    name_bn: Mapped[str] = mapped_column(String(80), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)

    species: Mapped["Species"] = relationship(back_populates="breeds")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Breed {self.name_en}>"
