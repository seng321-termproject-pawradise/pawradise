from datetime import datetime, timezone

from sqlalchemy import BigInteger, DateTime, Enum, Integer
from sqlalchemy.orm import Mapped, mapped_column

# BIGINT on MySQL; INTEGER on SQLite so that ids still auto-increment there
BigIntId = BigInteger().with_variant(Integer, "sqlite")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def enum_column(enum_class):
    """Stores the enum's value (for example "Available"), not its Python name."""
    return Enum(enum_class, values_callable=lambda e: [m.value for m in e], native_enum=True)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)