"""Domain constants lifted from the prototype.

These are national/species defaults. Anything a farm can change for itself
(feed prices above all) is copied into its own rows at signup and edited there;
the values here are only the starting point.

SPECIES_SEED / BREED_SEED / PLAN_SEED are consumed once, by the Alembic
migration that creates and seeds the species/breeds/plans tables. After that,
gestation days, gain ranges, tag prefixes and production kind all live on the
`species` row itself — nothing in the services layer reads these dicts again.
"""

from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum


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


class AnimalGroup(StrEnum):
    CATTLE = "cattle"
    SMALL_RUMINANT = "small_ruminant"
    POULTRY = "poultry"
    OTHER = "other"


class PlatformRole(StrEnum):
    USER = "user"
    SUPER_ADMIN = "super_admin"


class FarmRole(StrEnum):
    OWNER = "owner"
    STAFF = "staff"


class MemberStatus(StrEnum):
    INVITED = "invited"
    ACTIVE = "active"
    SUSPENDED = "suspended"


class Language(StrEnum):
    BN = "bn"
    EN = "en"


# Invitation and password-reset tokens: how long an invite stays open.
INVITE_TOKEN_EXPIRE_DAYS = 7


# Every staff permission flag that can be granted. Owners implicitly hold all
# of them; `finance.view` is the one that gates cost/margin fields on the wire.
STAFF_PERMISSIONS: tuple[str, ...] = (
    "animal.create",
    "animal.edit",
    "animal.archive",
    "weight.log",
    "feed.log",
    "production.log",
    "health.log",
    "photo.upload",
    "listing.manage",
    "feed_price.edit",
    "finance.view",
    "team.manage",
    "farm.settings",
)

# Permissions a newly invited staff member starts with. team.manage and
# farm.settings are deliberately excluded — they default to off.
DEFAULT_STAFF_PERMISSIONS: tuple[str, ...] = (
    "animal.create",
    "animal.edit",
    "weight.log",
    "feed.log",
    "production.log",
    "health.log",
    "photo.upload",
)


@dataclass(frozen=True)
class SpeciesSeed:
    code: str
    name_en: str
    name_bn: str
    animal_group: AnimalGroup
    tag_prefix: str
    production_kind: ProductionKind | None
    gestation_days: int | None
    normal_gain_low: Decimal
    normal_gain_high: Decimal
    typical_unit: str
    icon: str
    sort_order: int


# Gestation days: days from mating to delivery, None for poultry.
# Normal daily gain: healthy kg/day as (low, high) — gaining under the low
# bound is what the growth service flags.
SPECIES_SEED: list[SpeciesSeed] = [
    SpeciesSeed(
        code="cow",
        name_en="Cattle",
        name_bn="গরু",
        animal_group=AnimalGroup.CATTLE,
        tag_prefix="CW",
        production_kind=ProductionKind.MILK,
        gestation_days=283,
        normal_gain_low=Decimal("0.45"),
        normal_gain_high=Decimal("0.75"),
        typical_unit="litre",
        icon="cow",
        sort_order=10,
    ),
    SpeciesSeed(
        code="buffalo",
        name_en="Buffalo",
        name_bn="মহিষ",
        animal_group=AnimalGroup.CATTLE,
        tag_prefix="BF",
        production_kind=ProductionKind.MILK,
        gestation_days=310,
        normal_gain_low=Decimal("0.40"),
        normal_gain_high=Decimal("0.70"),
        typical_unit="litre",
        icon="buffalo",
        sort_order=20,
    ),
    SpeciesSeed(
        code="goat",
        name_en="Goat",
        name_bn="ছাগল",
        animal_group=AnimalGroup.SMALL_RUMINANT,
        tag_prefix="GT",
        production_kind=ProductionKind.MILK,
        gestation_days=150,
        normal_gain_low=Decimal("0.08"),
        normal_gain_high=Decimal("0.14"),
        typical_unit="litre",
        icon="goat",
        sort_order=30,
    ),
    SpeciesSeed(
        code="sheep",
        name_en="Sheep",
        name_bn="ভেড়া",
        animal_group=AnimalGroup.SMALL_RUMINANT,
        tag_prefix="SH",
        production_kind=None,
        gestation_days=152,
        normal_gain_low=Decimal("0.09"),
        normal_gain_high=Decimal("0.15"),
        typical_unit="kg",
        icon="sheep",
        sort_order=40,
    ),
    SpeciesSeed(
        code="hen",
        name_en="Chicken",
        name_bn="মুরগি",
        animal_group=AnimalGroup.POULTRY,
        tag_prefix="HN",
        production_kind=ProductionKind.EGG,
        gestation_days=None,
        normal_gain_low=Decimal("0.012"),
        normal_gain_high=Decimal("0.022"),
        typical_unit="egg",
        icon="chicken",
        sort_order=50,
    ),
    SpeciesSeed(
        code="duck",
        name_en="Duck",
        name_bn="হাঁস",
        animal_group=AnimalGroup.POULTRY,
        tag_prefix="DK",
        production_kind=ProductionKind.EGG,
        gestation_days=None,
        normal_gain_low=Decimal("0.014"),
        normal_gain_high=Decimal("0.025"),
        typical_unit="egg",
        icon="duck",
        sort_order=60,
    ),
    SpeciesSeed(
        code="pigeon",
        name_en="Pigeon",
        name_bn="কবুতর",
        animal_group=AnimalGroup.POULTRY,
        tag_prefix="PG",
        production_kind=None,
        gestation_days=None,
        normal_gain_low=Decimal("0.004"),
        normal_gain_high=Decimal("0.008"),
        typical_unit="head",
        icon="pigeon",
        sort_order=70,
    ),
    SpeciesSeed(
        code="quail",
        name_en="Quail",
        name_bn="কোয়েল",
        animal_group=AnimalGroup.POULTRY,
        tag_prefix="QL",
        production_kind=ProductionKind.EGG,
        gestation_days=None,
        normal_gain_low=Decimal("0.003"),
        normal_gain_high=Decimal("0.006"),
        typical_unit="egg",
        icon="quail",
        sort_order=80,
    ),
    SpeciesSeed(
        code="turkey",
        name_en="Turkey",
        name_bn="টার্কি",
        animal_group=AnimalGroup.POULTRY,
        tag_prefix="TK",
        production_kind=None,
        gestation_days=None,
        normal_gain_low=Decimal("0.05"),
        normal_gain_high=Decimal("0.09"),
        typical_unit="head",
        icon="turkey",
        sort_order=90,
    ),
    SpeciesSeed(
        code="goose",
        name_en="Goose",
        name_bn="রাজহাঁস",
        animal_group=AnimalGroup.POULTRY,
        tag_prefix="GS",
        production_kind=ProductionKind.EGG,
        gestation_days=None,
        normal_gain_low=Decimal("0.02"),
        normal_gain_high=Decimal("0.04"),
        typical_unit="egg",
        icon="goose",
        sort_order=100,
    ),
    SpeciesSeed(
        code="rabbit",
        name_en="Rabbit",
        name_bn="খরগোশ",
        animal_group=AnimalGroup.OTHER,
        tag_prefix="RB",
        production_kind=None,
        gestation_days=31,
        normal_gain_low=Decimal("0.02"),
        normal_gain_high=Decimal("0.04"),
        typical_unit="head",
        icon="rabbit",
        sort_order=110,
    ),
]


@dataclass(frozen=True)
class BreedSeed:
    species_code: str
    name_en: str
    name_bn: str


BREED_SEED: list[BreedSeed] = [
    BreedSeed("cow", "Sahiwal", "সাহিওয়াল"),
    BreedSeed("cow", "Red Chittagong", "লাল চট্টগ্রাম"),
    BreedSeed("cow", "Pabna", "পাবনা"),
    BreedSeed("cow", "Local cross", "দেশি সংকর"),
    BreedSeed("cow", "Holstein cross", "হলস্টেইন সংকর"),
    BreedSeed("goat", "Black Bengal", "ব্ল্যাক বেঙ্গল"),
    BreedSeed("goat", "Jamnapari", "যমুনাপারি"),
    BreedSeed("hen", "Deshi", "দেশি"),
    BreedSeed("hen", "Sonali", "সোনালি"),
    BreedSeed("hen", "Broiler", "ব্রয়লার"),
    BreedSeed("hen", "Layer", "লেয়ার"),
    BreedSeed("hen", "Fayoumi", "ফাইয়ুমি"),
    BreedSeed("duck", "Khaki Campbell", "খাকি ক্যাম্পবেল"),
    BreedSeed("duck", "Deshi", "দেশি"),
    BreedSeed("sheep", "Garole", "গারোল"),
]


@dataclass(frozen=True)
class PlanSeed:
    code: str
    name: str
    max_members: int
    max_animals: int | None
    price_bdt: Decimal
    features: dict = field(default_factory=dict)


# Placeholder limits/pricing — a row update whenever the real numbers land.
PLAN_SEED: list[PlanSeed] = [
    PlanSeed(
        code="basic",
        name="Basic",
        max_members=3,  # 1 owner + 2 staff
        max_animals=100,
        price_bdt=Decimal("0"),
        features={},
    ),
    PlanSeed(
        code="pro",
        name="Pro",
        max_members=10,
        max_animals=None,  # unlimited
        price_bdt=Decimal("999"),
        features={},
    ),
]

# Default farmgate rates, BDT.
DEFAULT_MILK_PRICE = Decimal("72")  # per litre
DEFAULT_EGG_PRICE = Decimal("12")  # per egg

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
