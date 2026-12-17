"""Common response / pagination schemas used by every router."""
import math
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class PaginationParams(BaseModel):
    page: int = 1
    page_size: int = 20

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    total_pages: int = Field(ge=0)

    @classmethod
    def create(cls, items: list[T], total: int, params: PaginationParams) -> "Page[T]":
        return cls(
            items=items, total=total, page=params.page, page_size=params.page_size,
            total_pages=math.ceil(total / params.page_size) if total else 0,
        )


class MessageResponse(BaseModel):
    message: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: Any | None = None
    request_id: str | None = None


class ErrorResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {
        "success": False,
        "error": {"code": "not_found", "message": "Product not found",
                  "details": None, "request_id": "9f1c2d..."},
    }})
    success: bool = False
    error: ErrorBody
