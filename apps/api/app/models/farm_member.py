"""Who belongs to a farm, in what role, and with which staff permissions.

Replaces the single `farms.owner_id` as the source of truth for access:
`owner_id` stays on `farms` (it still identifies who created it and cascades
account deletion), but every read/write scoping decision from here on goes
through this table. See app/core/permissions.py.
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import FarmRole, MemberStatus
from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.types import GUID, StringArray, enum_column

if TYPE_CHECKING:
    from app.models.farm import Farm
    from app.models.user import User


class FarmMember(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "farm_members"
    __table_args__ = (
        UniqueConstraint("farm_id", "user_id", name="uq_farm_members_farm_id_user_id"),
    )

    farm_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("farms.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    role: Mapped[FarmRole] = mapped_column(
        enum_column(FarmRole, name="farm_role", length=10), nullable=False
    )
    # Staff-only capability flags. Empty/ignored for an owner, who implicitly
    # holds every permission — see app/core/permissions.py.
    permissions: Mapped[list[str]] = mapped_column(StringArray(), default=list, nullable=False)
    status: Mapped[MemberStatus] = mapped_column(
        enum_column(MemberStatus, name="member_status", length=10),
        default=MemberStatus.INVITED,
        nullable=False,
    )
    invited_by: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL")
    )
    invited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    joined_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    farm: Mapped["Farm"] = relationship(
        back_populates="members", foreign_keys=[farm_id], lazy="selectin"
    )
    user: Mapped["User"] = relationship(foreign_keys=[user_id], lazy="selectin")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<FarmMember farm={self.farm_id} user={self.user_id} role={self.role}>"
