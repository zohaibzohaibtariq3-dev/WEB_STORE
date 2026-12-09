"""Reusable model mixins and column helpers."""
from datetime import datetime
from enum import Enum

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, Numeric, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column

# All money columns: exact decimal, never float.
Money = Numeric(12, 2)


class IdMixin:
    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


def enum_col(enum_cls: type[Enum], name: str) -> SAEnum:
    """VARCHAR + named CHECK constraint instead of a native PG enum type."""
    return SAEnum(
        enum_cls, name=name, native_enum=False, length=32, create_constraint=True,
        validate_strings=True, values_callable=lambda e: [m.value for m in e],
    )


def fk_col(target: str, *, ondelete: str | None = None, nullable: bool = False,
           index: bool = True, unique: bool = False):
    return mapped_column(
        BigInteger, ForeignKey(target, ondelete=ondelete),
        nullable=nullable, index=index and not unique, unique=unique,
    )
