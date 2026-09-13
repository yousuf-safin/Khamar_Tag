"""One photo a month is the whole feature. `month_key` is what the grid groups by."""

import uuid
from datetime import date

from sqlalchemy import Boolean, Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.types import GUID


class Photo(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "photos"

    animal_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("animals.id", ondelete="CASCADE"), index=True, nullable=False
    )
    taken_on: Mapped[date] = mapped_column(Date, nullable=False)
    month_key: Mapped[str] = mapped_column(String(7), nullable=False, index=True)  # YYYY-MM
    storage_path: Mapped[str] = mapped_column(String(512), nullable=False)
    is_cover: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    animal: Mapped["Animal"] = relationship(back_populates="photos")  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Photo {self.month_key}>"
