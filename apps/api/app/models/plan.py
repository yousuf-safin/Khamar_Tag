"""Seat and animal limits per subscription tier.

`max_members`/`max_animals` are read at the point a limit is enforced (an
invitation being accepted, an animal being created) so raising a limit later
is a row update, not a deploy.
"""

from decimal import Decimal

from sqlalchemy import JSON, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.types import Money


class Plan(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "plans"

    code: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    max_members: Mapped[int] = mapped_column(Integer, nullable=False)
    max_animals: Mapped[int | None] = mapped_column(Integer)
    price_bdt: Mapped[Decimal] = mapped_column(Money(), nullable=False)
    features: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Plan {self.code}>"
