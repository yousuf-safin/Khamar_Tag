"""Importing this package registers every table on Base.metadata.

Alembic and the test fixtures both rely on that, so keep the re-exports.
"""

from app.models.animal import Animal
from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.breeding import BreedingRecord
from app.models.farm import Farm
from app.models.feed import FeedEntry, FeedItem, FeedPriceHistory
from app.models.health import HealthRecord
from app.models.listing import Listing, Sale
from app.models.photo import Photo
from app.models.production import ProductionEntry
from app.models.user import User
from app.models.weight import WeightEntry

__all__ = [
    "Animal",
    "Base",
    "BreedingRecord",
    "Farm",
    "FeedEntry",
    "FeedItem",
    "FeedPriceHistory",
    "HealthRecord",
    "Listing",
    "Photo",
    "ProductionEntry",
    "Sale",
    "TimestampMixin",
    "UUIDMixin",
    "User",
    "WeightEntry",
]
