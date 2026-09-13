"""Domain constants lifted from the prototype.

These are national/species defaults. Anything a farm can change for itself
(feed prices above all) is copied into its own rows at signup and edited there;
the values here are only the starting point.
"""

from decimal import Decimal
from enum import StrEnum


class Species(StrEnum):
    COW = "cow"
    GOAT = "goat"
    HEN = "hen"


class Sex(StrEnum):
    MALE = "male"
    FEMALE = "female"


class AnimalStatus(StrEnum):
    ACTIVE = "active"
    SOLD = "sold"
    DEAD = "dead"
    ARCHIVED = "archived"


class ProductionKind(StrEnum):
    MILK = "milk"
    EGG = "egg"


class HealthKind(StrEnum):
    VACCINE = "vaccine"
    DEWORMING = "deworming"
    TREATMENT = "treatment"
    CHECKUP = "checkup"


class BreedingState(StrEnum):
    DRY = "dry"
    PREGNANT = "pregnant"
    LACTATING = "lactating"
    LAYING = "laying"


class ListingStatus(StrEnum):
    ACTIVE = "active"
    SOLD = "sold"
    WITHDRAWN = "withdrawn"


# Days from mating to delivery. Poultry never uses this.
GESTATION_DAYS: dict[Species, int] = {
    Species.COW: 283,
    Species.GOAT: 150,
}

# Healthy daily weight gain, kg/day, as (low, high).
# Gaining under the low bound is what the growth service flags.
NORMAL_DAILY_GAIN: dict[Species, tuple[Decimal, Decimal]] = {
    Species.COW: (Decimal("0.45"), Decimal("0.75")),
    Species.GOAT: (Decimal("0.08"), Decimal("0.14")),
    Species.HEN: (Decimal("0.012"), Decimal("0.022")),
}

# Default farmgate rates, BDT.
DEFAULT_MILK_PRICE = Decimal("72")  # per litre
DEFAULT_EGG_PRICE = Decimal("12")  # per egg

# Tag prefix per species, e.g. CW-0142.
TAG_PREFIX: dict[Species, str] = {
    Species.COW: "CW",
    Species.GOAT: "GT",
    Species.HEN: "HN",
}

# Seeded into feed_items for every new farm. (name_en, name_bn, price_per_kg)
DEFAULT_FEED_CATALOGUE: list[tuple[str, str, Decimal]] = [
    ("Rice bran", "কুঁড়া", Decimal("38")),
    ("Wheat bran", "ভুসি", Decimal("44")),
    ("Mustard cake", "খৈল", Decimal("58")),
    ("Napier grass", "নেপিয়ার ঘাস", Decimal("5")),
    ("Straw", "খড়", Decimal("9")),
    ("Layer feed", "লেয়ার ফিড", Decimal("62")),
    ("Broiler feed", "ব্রয়লার ফিড", Decimal("66")),
    ("Molasses", "চিটাগুড়", Decimal("70")),
]

# Alert lead times, in days.
PREGNANCY_ALERT_DAYS = 45
VACCINE_ALERT_DAYS = 10
STALE_WEIGHT_DAYS = 35

# Default reporting window.
DEFAULT_REPORT_DAYS = 30
