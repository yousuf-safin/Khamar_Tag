"""Column types shared by every model.

Two of these exist to keep the same models running on Postgres in production
and SQLite in the test suite: Postgres UUID and NUMERIC are both spelled
differently there, so the choice is made per dialect at compile time.
"""

import json
import uuid
from decimal import Decimal

from sqlalchemy import CHAR, Numeric, String, Text, TypeDecorator
from sqlalchemy.dialects.postgresql import ARRAY as PG_ARRAY
from sqlalchemy.dialects.postgresql import UUID as PG_UUID


class GUID(TypeDecorator):
    """UUID on Postgres, 36-char string elsewhere. Always a uuid.UUID in Python."""

    impl = CHAR
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_UUID(as_uuid=True))
        return dialect.type_descriptor(CHAR(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if not isinstance(value, uuid.UUID):
            value = uuid.UUID(str(value))
        return value if dialect.name == "postgresql" else str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))


class Money(TypeDecorator):
    """BDT as numeric(12,2). Never a float — see DATA_MODEL.md."""

    impl = Numeric
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(Numeric(12, 2))
        # SQLite has no real decimal type; store the text and parse it back.
        return dialect.type_descriptor(String(24))

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        value = Decimal(str(value)).quantize(Decimal("0.01"))
        return value if dialect.name == "postgresql" else str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return Decimal(str(value))


class Quantity(TypeDecorator):
    """Weights and feed quantities as numeric(10,3). Same dialect story as Money."""

    impl = Numeric
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(Numeric(10, 3))
        return dialect.type_descriptor(String(24))

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        value = Decimal(str(value)).quantize(Decimal("0.001"))
        return value if dialect.name == "postgresql" else str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return Decimal(str(value))


class StringArray(TypeDecorator):
    """A list[str] as a Postgres text[], JSON-encoded text elsewhere.

    Used for `farm_members.permissions`: a handful of short permission
    tokens, never queried by individual element, so JSON-on-SQLite is a fine
    trade for keeping the test suite dependency-free.
    """

    impl = Text
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_ARRAY(String))
        return dialect.type_descriptor(Text())

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        value = list(value)
        return value if dialect.name == "postgresql" else json.dumps(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return []
        if dialect.name == "postgresql":
            return list(value)
        return json.loads(value) if value else []


def enum_column(enum_cls, *, name: str, length: int):
    """A VARCHAR + check constraint holding the enum's *values*, not its names.

    SQLAlchemy stores `Species.COW` as "COW" by default; the API speaks "cow",
    and having the database agree with the wire format is worth the one line.
    """
    from sqlalchemy import Enum as SAEnum

    return SAEnum(
        enum_cls,
        name=name,
        native_enum=False,
        length=length,
        values_callable=lambda e: [m.value for m in e],
    )
