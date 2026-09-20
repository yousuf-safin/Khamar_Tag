"""A pending team invite, by phone number — that's what farmers have.

The seat limit (plans.max_members) is checked when an invitation is
*accepted*, not when it is sent — see routes/farm_members.py.
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import FarmRole
from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.types import GUID, StringArray, enum_column

if TYPE_CHECKING:
    from app.models.farm import Farm
    from app.models.user import User


class Invitation(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "invitations"

    farm_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("farms.id", ondelete="CASCADE"), index=True, nullable=False
    )
    phone: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    role: Mapped[FarmRole] = mapped_column(
        enum_column(FarmRole, name="invitation_role", length=10), nullable=False
    )
    permissions: Mapped[list[str]] = mapped_column(StringArray(), default=list, nullable=False)
    token: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    farm: Mapped["Farm"] = relationship(lazy="selectin")
    inviter: Mapped["User"] = relationship(foreign_keys=[created_by], lazy="selectin")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Invitation {self.phone} -> farm {self.farm_id}>"
