"""Every re-tag, so an old QR printed on an ear tag keeps resolving.

See app/api/v1/routes/public.py: a tag miss falls back to this table before
returning 404, and redirects to the animal's current tag.
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.types import GUID

if TYPE_CHECKING:
    from app.models.animal import Animal


class TagHistory(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "tag_history"

    animal_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("animals.id", ondelete="CASCADE"), index=True, nullable=False
    )
    old_tag: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    new_tag: Mapped[str] = mapped_column(String(20), nullable=False)
    changed_by: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL")
    )
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    animal: Mapped["Animal"] = relationship()

    def __repr__(self) -> str:  # pragma: no cover
        return f"<TagHistory {self.old_tag} -> {self.new_tag}>"
