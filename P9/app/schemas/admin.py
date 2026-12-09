from datetime import date, datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.shopping import IdType


# ---------------- dashboard ----------------
class CustomerBrief(BaseModel):
    id: IdType
    email: Optional[str] = None
    name: Optional[str] = None


class DashTotals(BaseModel):
    users: int
    products: int
    active_products: int
    orders: int


class DashRevenue(BaseModel):
    gross: Decimal = Field(description="Paid payments (including later refunded ones)")
    refunded: Decimal = Field(description="Completed refunds")
    net: Decimal
    period_gross: Decimal
    period_refunded: Decimal
    period_net: Decimal


class DashOrders(BaseModel):
    pending: int
    in_period: int
    by_status: dict[str, int]


class DashAttention(BaseModel):
    pending_orders: int
    payments_awaiting_confirmation: int
    pending_returns: int
    pending_reviews: int
    open_refunds: int
    low_stock_items: int


class RecentOrder(BaseModel):
    id: int
    order_number: str
    status: str
    payment_status: str
    payment_method: str
    total: Decimal
    currency: str
    created_at: datetime
    customer: Optional[CustomerBrief] = None


class BestSeller(BaseModel):
    product_id: int
    product_name: str
    units_sold: int
    revenue: Decimal


class StockItem(BaseModel):
    product_id: int
    product_name: str
    sku: str
    variant_id: Optional[int]
    color: Optional[str]
    size: Optional[str]
    stock_quantity: int


class DashboardOut(BaseModel):
    period_days: int
    low_stock_threshold: int
    totals: DashTotals
    revenue: DashRevenue
    orders: DashOrders
    attention: DashAttention
    recent_orders: list[RecentOrder]
    best_selling: list[BestSeller]
    low_stock: list[StockItem]


class RevenuePoint(BaseModel):
    period: str = Field(description="YYYY-MM-DD for daily, YYYY-MM for monthly")
    payments: int
    revenue: Decimal


class RevenueSeries(BaseModel):
    days: int
    group: Literal["day", "month"]
    total: Decimal
    points: list[RevenuePoint]


class AdminRefundOut(BaseModel):
    id: int
    payment_id: int
    payment_reference: str
    order_id: int
    order_number: str
    amount: Decimal
    reason: Optional[str]
    status: str
    provider_reference: Optional[str]
    created_at: datetime
    completed_at: Optional[datetime]


# ---------------- users ----------------
class AdminUserOut(BaseModel):
    id: IdType
    email: Optional[str] = None
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    account_type: Optional[str] = None
    brand_name: Optional[str] = None
    is_active: Optional[bool] = None
    is_verified: Optional[bool] = None
    role: Optional[str] = None
    created_at: Optional[datetime] = None
    last_login: Optional[datetime] = None


class UserStats(BaseModel):
    orders: int
    total_spent: Decimal
    last_order_at: Optional[datetime]
    reviews: int
    returns: int


class AdminUserDetail(AdminUserOut):
    stats: UserStats


class SetActive(BaseModel):
    is_active: bool


class SetRole(BaseModel):
    role: Literal["admin", "customer"]

    model_config = ConfigDict(json_schema_extra={"example": {"role": "admin"}})
