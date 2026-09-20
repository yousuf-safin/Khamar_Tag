"""The animal catalogue. Gestation days, gain bands and production kind live
here, not in a Python dict — a species can be added by a super admin without
a code change.
"""

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import AnimalGroup, ProductionKind
from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.types import Quantity, enum_column

if TYPE_CHECKING:
    from app.models.breed import Breed


class Species(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "species"

    code: Mapped[str] = mapped_column(String(30), unique=True, index=True, nullable=False)
    name_en: Mapped[str] = mapped_column(String(80), nullable=False)
    name_bn: Mapped[str] = mapped_column(String(80), nullable=False)
    animal_group: Mapped[AnimalGroup] = mapped_column(
        enum_column(AnimalGroup, name="animal_group", length=20), nullable=False
    )
    tag_prefix: Mapped[str] = mapped_column(String(2), unique=True, nullable=False)
    production_kind: Mapped[ProductionKind | None] = mapped_column(
        enum_column(ProductionKind, name="species_production_kind", length=8)
    )
    # Days from mating to delivery. Null for poultry, which never gestates.
    gestation_days: Mapped[int | None] = mapped_column(Integer)
    normal_gain_low: Mapped[Decimal] = mapped_column(Quantity(), nullable=False)
    normal_gain_high: Mapped[Decimal] = mapped_column(Quantity(), nullable=False)
    typical_unit: Mapped[str] = mapped_column(String(20), nullable=False)
    icon: Mapped[str | None] = mapped_column(String(40))
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    breeds: Mapped[list["Breed"]] = relationship(back_populates="species", order_by="Breed.name_en")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Species {self.code}>"
