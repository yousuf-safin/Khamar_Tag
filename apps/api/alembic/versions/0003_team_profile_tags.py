"""team management, profile, farm settings, tag history

Adds invitations and tag_history; users gains display_name/photo_path/
language/last_active_at; farms gains tag_prefix/plan_code/settings/is_active.

Existing farms are backfilled with a suggested tag_prefix (the same
algorithm services/tagging.py uses for new farms) and plan_code='basic'.

Revision ID: 0003
Revises: 0002
Create Date: 2026-09-15
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op
from app.models.types import GUID, StringArray
from app.services.tagging import suggest_tag_prefix

revision: str = "0003"
down_revision: str | None = "0002"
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
    # users: display_name, photo_path, language, last_active_at
    # ------------------------------------------------------------------
    op.add_column("users", sa.Column("display_name", sa.String(length=120), nullable=True))
    op.add_column("users", sa.Column("photo_path", sa.String(length=512), nullable=True))
    op.add_column(
        "users",
        sa.Column(
            "language",
            _enum("bn", "en", name="language", length=4),
            nullable=False,
            server_default="bn",
        ),
    )
    op.add_column("users", sa.Column("last_active_at", sa.DateTime(timezone=True), nullable=True))

    # ------------------------------------------------------------------
    # farms: tag_prefix, plan_code, settings, is_active
    # ------------------------------------------------------------------
    op.add_column("farms", sa.Column("tag_prefix", sa.String(length=10), nullable=True))
    op.add_column(
        "farms",
        sa.Column("plan_code", sa.String(length=20), nullable=False, server_default="basic"),
    )
    op.add_column("farms", sa.Column("settings", sa.JSON(), nullable=False, server_default="{}"))
    op.add_column(
        "farms",
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_foreign_key("fk_farms_plan_code_plans", "farms", "plans", ["plan_code"], ["code"])

    conn = op.get_bind()
    farms_table = sa.table(
        "farms",
        sa.column("id", GUID()),
        sa.column("name", sa.String()),
        sa.column("tag_prefix", sa.String()),
    )
    for row in conn.execute(sa.select(farms_table.c.id, farms_table.c.name)).fetchall():
        conn.execute(
            farms_table.update()
            .where(farms_table.c.id == row.id)
            .values(tag_prefix=suggest_tag_prefix(row.name))
        )
    op.alter_column("farms", "tag_prefix", nullable=False)

    # ------------------------------------------------------------------
    # invitations
    # ------------------------------------------------------------------
    op.create_table(
        "invitations",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("farm_id", GUID(), nullable=False),
        sa.Column("phone", sa.String(length=20), nullable=False),
        sa.Column(
            "role", _enum("owner", "staff", name="invitation_role", length=10), nullable=False
        ),
        sa.Column("permissions", StringArray(), nullable=False),
        sa.Column("token", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", GUID(), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["farm_id"], ["farms.id"], name="fk_invitations_farm_id_farms", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], name="fk_invitations_created_by_users", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_invitations"),
        sa.UniqueConstraint("token", name="uq_invitations_token"),
    )
    op.create_index("ix_invitations_farm_id", "invitations", ["farm_id"])
    op.create_index("ix_invitations_phone", "invitations", ["phone"])
    op.create_index("ix_invitations_token", "invitations", ["token"])

    # ------------------------------------------------------------------
    # tag_history
    # ------------------------------------------------------------------
    op.create_table(
        "tag_history",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("animal_id", GUID(), nullable=False),
        sa.Column("old_tag", sa.String(length=20), nullable=False),
        sa.Column("new_tag", sa.String(length=20), nullable=False),
        sa.Column("changed_by", GUID(), nullable=True),
        sa.Column(
            "changed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["animal_id"],
            ["animals.id"],
            name="fk_tag_history_animal_id_animals",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["changed_by"],
            ["users.id"],
            name="fk_tag_history_changed_by_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_tag_history"),
    )
    op.create_index("ix_tag_history_animal_id", "tag_history", ["animal_id"])
    op.create_index("ix_tag_history_old_tag", "tag_history", ["old_tag"])


def downgrade() -> None:
    op.drop_table("tag_history")
    op.drop_table("invitations")

    op.drop_constraint("fk_farms_plan_code_plans", "farms", type_="foreignkey")
    op.drop_column("farms", "is_active")
    op.drop_column("farms", "settings")
    op.drop_column("farms", "plan_code")
    op.drop_column("farms", "tag_prefix")

    op.drop_column("users", "last_active_at")
    op.drop_column("users", "language")
    op.drop_column("users", "photo_path")
    op.drop_column("users", "display_name")
