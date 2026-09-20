"""The record everything else hangs off.

`head_count` is what makes a poultry flock work: one row, sixty birds, and the
production service divides by it to get a lay rate.
"""

import uuid
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Date, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import AnimalStatus, Sex
from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.types import GUID, Money, enum_column

if TYPE_CHECKING:
    from app.models.breed import Breed
    from app.models.breeding import BreedingRecord
    from app.models.farm import Farm
    from app.models.feed import FeedEntry
    from app.models.health import HealthRecord
    from app.models.listing import Listing, Sale
    from app.models.photo import Photo
    from app.models.production import ProductionEntry
    from app.models.species import Species
    from app.models.weight import WeightEntry


class Animal(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "animals"
    __table_args__ = (UniqueConstraint("farm_id", "tag", name="uq_animals_farm_id_tag"),)

    farm_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("farms.id", ondelete="CASCADE"), index=True, nullable=False
    )
    tag: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    species_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("species.id"), index=True, nullable=False
    )
    # Free text stays authoritative — a farmer may type a breed that is not in
    # the catalogue. breed_id is only ever a suggestion, hence SET NULL.
    breed: Mapped[str | None] = mapped_column(String(120))
    breed_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("breeds.id", ondelete="SET NULL")
    )
    sex: Mapped[Sex] = mapped_column(enum_column(Sex, name="sex", length=8), nullable=False)
    date_of_birth: Mapped[date | None] = mapped_column(Date)
    head_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    purchase_date: Mapped[date | None] = mapped_column(Date)
    purchase_price: Mapped[Decimal | None] = mapped_column(Money())

    status: Mapped[AnimalStatus] = mapped_column(
        enum_column(AnimalStatus, name="animal_status", length=10),
        default=AnimalStatus.ACTIVE,
        nullable=False,
        index=True,
    )
    mother_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("animals.id", ondelete="SET NULL")
    )

    farm: Mapped["Farm"] = relationship(back_populates="animals", lazy="selectin")
    species: Mapped["Species"] = relationship(lazy="selectin")
    breed_record: Mapped["Breed | None"] = relationship(lazy="selectin")
    mother: Mapped["Animal | None"] = relationship(remote_side="Animal.id", lazy="selectin")
    offspring: Mapped[list["Animal"]] = relationship(back_populates="mother", viewonly=True)

    weights: Mapped[list["WeightEntry"]] = relationship(
        back_populates="animal", cascade="all, delete-orphan", order_by="WeightEntry.recorded_on"
    )
    feed_entries: Mapped[list["FeedEntry"]] = relationship(
        back_populates="animal", cascade="all, delete-orphan", order_by="FeedEntry.fed_on.desc()"
    )
    production: Mapped[list["ProductionEntry"]] = relationship(
        back_populates="animal",
        cascade="all, delete-orphan",
        order_by="ProductionEntry.recorded_on.desc()",
    )
    health_records: Mapped[list["HealthRecord"]] = relationship(
        back_populates="animal",
        cascade="all, delete-orphan",
        order_by="HealthRecord.occurred_on.desc()",
    )
    breeding_records: Mapped[list["BreedingRecord"]] = relationship(
        back_populates="animal",
        cascade="all, delete-orphan",
        order_by="BreedingRecord.created_at.desc()",
    )
    photos: Mapped[list["Photo"]] = relationship(
        back_populates="animal", cascade="all, delete-orphan", order_by="Photo.month_key"
    )
    listings: Mapped[list["Listing"]] = relationship(
        back_populates="animal", cascade="all, delete-orphan", order_by="Listing.listed_at.desc()"
    )
    sale: Mapped["Sale | None"] = relationship(
        back_populates="animal", cascade="all, delete-orphan", uselist=False
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Animal {self.tag} {self.name}>"
