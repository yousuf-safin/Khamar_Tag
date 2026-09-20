"""roles, species catalogue, farm membership

Adds farm_members/species/breeds/plans, converts animals.species (a 3-value
enum) into animals.species_id (a FK into the new species table), and backs
every existing farm's owner into an active farm_members row.

Written by hand, like 0001: the custom GUID/Money/Quantity/StringArray types
render as their Postgres forms here, and the seed data (species/breeds/plans)
is a one-time data migration, not something a future model change should
retroactively alter.

Revision ID: 0002
Revises: 0001
Create Date: 2026-09-14
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op
from app.core.constants import BREED_SEED, PLAN_SEED, SPECIES_SEED
from app.models.types import GUID, Money, Quantity, StringArray

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def _enum(*values: str, name: str, length: int) -> sa.Enum:
    return sa.Enum(*values, name=name, native_enum=False, length=length)


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    ]


def upgrade() -> None:
    # ------------------------------------------------------------------
    # species / breeds / plans
    # ------------------------------------------------------------------
    op.create_table(
        "species",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("name_en", sa.String(length=80), nullable=False),
        sa.Column("name_bn", sa.String(length=80), nullable=False),
        sa.Column(
            "animal_group",
            _enum("cattle", "small_ruminant", "poultry", "other", name="animal_group", length=20),
            nullable=False,
        ),
        sa.Column("tag_prefix", sa.String(length=2), nullable=False),
        sa.Column(
            "production_kind",
            _enum("milk", "egg", name="species_production_kind", length=8),
            nullable=True,
        ),
        sa.Column("gestation_days", sa.Integer(), nullable=True),
        sa.Column("normal_gain_low", Quantity(), nullable=False),
        sa.Column("normal_gain_high", Quantity(), nullable=False),
        sa.Column("typical_unit", sa.String(length=20), nullable=False),
        sa.Column("icon", sa.String(length=40), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_species"),
        sa.UniqueConstraint("code", name="uq_species_code"),
        sa.UniqueConstraint("tag_prefix", name="uq_species_tag_prefix"),
    )
    op.create_index("ix_species_code", "species", ["code"])

    op.create_table(
        "breeds",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("species_id", GUID(), nullable=False),
        sa.Column("name_en", sa.String(length=80), nullable=False),
        sa.Column("name_bn", sa.String(length=80), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["species_id"], ["species.id"], name="fk_breeds_species_id_species", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_breeds"),
        sa.UniqueConstraint("species_id", "name_en", name="uq_breeds_species_id_name_en"),
    )
    op.create_index("ix_breeds_species_id", "breeds", ["species_id"])

    op.create_table(
        "plans",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("max_members", sa.Integer(), nullable=False),
        sa.Column("max_animals", sa.Integer(), nullable=True),
        sa.Column("price_bdt", Money(), nullable=False),
        sa.Column("features", sa.JSON(), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_plans"),
        sa.UniqueConstraint("code", name="uq_plans_code"),
    )
    op.create_index("ix_plans_code", "plans", ["code"])

    # ------------------------------------------------------------------
    # users: platform_role
    # ------------------------------------------------------------------
    op.add_column(
        "users",
        sa.Column(
            "platform_role",
            _enum("user", "super_admin", name="platform_role", length=20),
            nullable=False,
            server_default="user",
        ),
    )

    # ------------------------------------------------------------------
    # farm_members
    # ------------------------------------------------------------------
    op.create_table(
        "farm_members",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("farm_id", GUID(), nullable=False),
        sa.Column("user_id", GUID(), nullable=False),
        sa.Column("role", _enum("owner", "staff", name="farm_role", length=10), nullable=False),
        sa.Column("permissions", StringArray(), nullable=False),
        sa.Column(
            "status",
            _enum("invited", "active", "suspended", name="member_status", length=10),
            nullable=False,
        ),
        sa.Column("invited_by", GUID(), nullable=True),
        sa.Column("invited_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["farm_id"], ["farms.id"], name="fk_farm_members_farm_id_farms", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_farm_members_user_id_users", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["invited_by"],
            ["users.id"],
            name="fk_farm_members_invited_by_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_farm_members"),
        sa.UniqueConstraint("farm_id", "user_id", name="uq_farm_members_farm_id_user_id"),
    )
    op.create_index("ix_farm_members_farm_id", "farm_members", ["farm_id"])
    op.create_index("ix_farm_members_user_id", "farm_members", ["user_id"])

    # ------------------------------------------------------------------
    # animals: species -> species_id, + breed_id
    # ------------------------------------------------------------------
    op.add_column("animals", sa.Column("species_id", GUID(), nullable=True))
    op.add_column("animals", sa.Column("breed_id", GUID(), nullable=True))

    conn = op.get_bind()

    # --- seed species, breeds, plans -------------------------------------
    species_table = sa.table(
        "species",
        sa.column("id", GUID()),
        sa.column("code", sa.String()),
        sa.column("name_en", sa.String()),
        sa.column("name_bn", sa.String()),
        sa.column("animal_group", sa.String()),
        sa.column("tag_prefix", sa.String()),
        sa.column("production_kind", sa.String()),
        sa.column("gestation_days", sa.Integer()),
        sa.column("normal_gain_low", Quantity()),
        sa.column("normal_gain_high", Quantity()),
        sa.column("typical_unit", sa.String()),
        sa.column("icon", sa.String()),
        sa.column("sort_order", sa.Integer()),
        sa.column("is_active", sa.Boolean()),
    )
    species_ids: dict[str, uuid.UUID] = {seed.code: uuid.uuid4() for seed in SPECIES_SEED}
    conn.execute(
        species_table.insert(),
        [
            {
                "id": species_ids[seed.code],
                "code": seed.code,
                "name_en": seed.name_en,
                "name_bn": seed.name_bn,
                "animal_group": seed.animal_group.value,
                "tag_prefix": seed.tag_prefix,
                "production_kind": seed.production_kind.value if seed.production_kind else None,
                "gestation_days": seed.gestation_days,
                "normal_gain_low": seed.normal_gain_low,
                "normal_gain_high": seed.normal_gain_high,
                "typical_unit": seed.typical_unit,
                "icon": seed.icon,
                "sort_order": seed.sort_order,
                "is_active": True,
            }
            for seed in SPECIES_SEED
        ],
    )

    breeds_table = sa.table(
        "breeds",
        sa.column("id", GUID()),
        sa.column("species_id", GUID()),
        sa.column("name_en", sa.String()),
        sa.column("name_bn", sa.String()),
        sa.column("is_active", sa.Boolean()),
    )
    conn.execute(
        breeds_table.insert(),
        [
            {
                "id": uuid.uuid4(),
                "species_id": species_ids[breed.species_code],
                "name_en": breed.name_en,
                "name_bn": breed.name_bn,
                "is_active": True,
            }
            for breed in BREED_SEED
        ],
    )

    plans_table = sa.table(
        "plans",
        sa.column("id", GUID()),
        sa.column("code", sa.String()),
        sa.column("name", sa.String()),
        sa.column("max_members", sa.Integer()),
        sa.column("max_animals", sa.Integer()),
        sa.column("price_bdt", Money()),
        sa.column("features", sa.JSON()),
    )
    conn.execute(
        plans_table.insert(),
        [
            {
                "id": uuid.uuid4(),
                "code": plan.code,
                "name": plan.name,
                "max_members": plan.max_members,
                "max_animals": plan.max_animals,
                "price_bdt": plan.price_bdt,
                "features": plan.features,
            }
            for plan in PLAN_SEED
        ],
    )

    # --- backfill animals.species_id from the old species column ---------
    animals_table = sa.table(
        "animals", sa.column("species", sa.String()), sa.column("species_id", GUID())
    )
    for code, species_id in species_ids.items():
        conn.execute(
            animals_table.update()
            .where(animals_table.c.species == code)
            .values(species_id=species_id)
        )

    op.alter_column("animals", "species_id", nullable=False)
    op.create_index("ix_animals_species_id", "animals", ["species_id"])
    op.create_foreign_key(
        "fk_animals_species_id_species", "animals", "species", ["species_id"], ["id"]
    )
    op.create_foreign_key(
        "fk_animals_breed_id_breeds",
        "animals",
        "breeds",
        ["breed_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.drop_column("animals", "species")

    # --- backfill farm_members: every existing farm's owner becomes an
    #     active owner member ---------------------------------------------
    farms_table = sa.table(
        "farms",
        sa.column("id", GUID()),
        sa.column("owner_id", GUID()),
        sa.column("created_at", sa.DateTime(timezone=True)),
    )
    farm_members_table = sa.table(
        "farm_members",
        sa.column("id", GUID()),
        sa.column("farm_id", GUID()),
        sa.column("user_id", GUID()),
        sa.column("role", sa.String()),
        sa.column("permissions", StringArray()),
        sa.column("status", sa.String()),
        sa.column("joined_at", sa.DateTime(timezone=True)),
    )
    farms = conn.execute(
        sa.select(farms_table.c.id, farms_table.c.owner_id, farms_table.c.created_at)
    ).fetchall()
    if farms:
        conn.execute(
            farm_members_table.insert(),
            [
                {
                    "id": uuid.uuid4(),
                    "farm_id": farm.id,
                    "user_id": farm.owner_id,
                    "role": "owner",
                    "permissions": [],
                    "status": "active",
                    "joined_at": farm.created_at,
                }
                for farm in farms
            ],
        )


def downgrade() -> None:
    # Best-effort: only restores cow/goat/hen. If any animal was created with
    # one of the eight species added in this revision, the NOT NULL below
    # will fail — downgrading past this point requires reassigning or
    # removing those animals first.
    op.add_column(
        "animals",
        sa.Column("species", _enum("cow", "goat", "hen", name="species", length=8), nullable=True),
    )
    conn = op.get_bind()
    animals_table = sa.table(
        "animals", sa.column("species", sa.String()), sa.column("species_id", GUID())
    )
    species_table = sa.table("species", sa.column("id", GUID()), sa.column("code", sa.String()))
    codes = conn.execute(sa.select(species_table.c.id, species_table.c.code)).fetchall()
    for row in codes:
        if row.code in ("cow", "goat", "hen"):
            conn.execute(
                animals_table.update()
                .where(animals_table.c.species_id == row.id)
                .values(species=row.code)
            )
    op.alter_column("animals", "species", nullable=False)

    op.drop_constraint("fk_animals_breed_id_breeds", "animals", type_="foreignkey")
    op.drop_constraint("fk_animals_species_id_species", "animals", type_="foreignkey")
    op.drop_index("ix_animals_species_id", table_name="animals")
    op.drop_column("animals", "breed_id")
    op.drop_column("animals", "species_id")

    op.drop_table("farm_members")
    op.drop_column("users", "platform_role")

    op.drop_table("plans")
    op.drop_table("breeds")
    op.drop_table("species")
