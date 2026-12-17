from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

# Money is Decimal end-to-end and serialized as a string in JSON (no float rounding).
MoneyAmount = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
PositiveMoney = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]
Slug = Annotated[str, Field(min_length=1, max_length=140, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")]


class ORMModel(BaseModel):
    """Base for response schemas built from SQLAlchemy objects."""
    model_config = ConfigDict(from_attributes=True)


class StrictRequest(BaseModel):
    """Base for request bodies: unknown fields (e.g. client-sent totals) are rejected."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
