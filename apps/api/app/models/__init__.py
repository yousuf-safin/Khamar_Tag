"""Importing this package registers every table on Base.metadata.

Alembic and the test fixtures both rely on that, so keep the re-exports.
"""

from app.models.animal import Animal
from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.breed import Breed
from app.models.breeding import BreedingRecord
from app.models.farm import Farm
from app.models.farm_member import FarmMember
from app.models.feed import FeedEntry, FeedItem, FeedPriceHistory
from app.models.health import HealthRecord
from app.models.invitation import Invitation
from app.models.listing import Listing, Sale
from app.models.photo import Photo
from app.models.plan import Plan
from app.models.production import ProductionEntry
from app.models.species import Species
from app.models.tag_history import TagHistory
from app.models.user import User
from app.models.weight import WeightEntry

__all__ = [
    "Animal",
    "Base",
    "Breed",
    "BreedingRecord",
    "Farm",
    "FarmMember",
    "FeedEntry",
    "FeedItem",
    "FeedPriceHistory",
    "HealthRecord",
    "Invitation",
    "Listing",
    "Photo",
    "Plan",
    "ProductionEntry",
    "Sale",
    "Species",
    "TagHistory",
    "TimestampMixin",
    "UUIDMixin",
    "User",
    "WeightEntry",
]
