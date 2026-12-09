"""Server-side money math. Checkout (Phase 6) must reuse these functions.

All amounts are Decimal rounded half-up to 2 places. Delivery config (Phase 7 will replace with shipping methods):
  DELIVERY_FEE (default 15.00), FREE_DELIVERY_THRESHOLD (default 200.00, applied to total after discounts).
"""
import os
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def money(value) -> Decimal:
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class BaseTotals:
    subtotal: Decimal          # sum of regular price * qty
    product_discount: Decimal  # savings from discounted_price
    merchandise_total: Decimal # subtotal - product_discount (what promo codes apply to)
    item_count: int


@dataclass(frozen=True)
class Totals:
    subtotal: Decimal
    product_discount: Decimal
    promo_discount: Decimal
    discount_total: Decimal
    delivery_fee: Decimal
    total: Decimal
    item_count: int


def base_totals(lines) -> BaseTotals:
    """lines: iterable of (regular_price, final_price, quantity)."""
    subtotal = ZERO
    discount = ZERO
    count = 0
    for regular, final, qty in lines:
        subtotal += Decimal(regular) * qty
        discount += (Decimal(regular) - Decimal(final)) * qty
        count += qty
    subtotal, discount = money(subtotal), money(discount)
    return BaseTotals(subtotal, discount, money(subtotal - discount), count)


def delivery_fee(amount_after_discounts: Decimal) -> Decimal:
    if amount_after_discounts <= 0:
        return ZERO
    fee = money(os.getenv("DELIVERY_FEE", "15.00"))
    threshold = money(os.getenv("FREE_DELIVERY_THRESHOLD", "200.00"))
    return ZERO if amount_after_discounts >= threshold else fee


def finalize(base: BaseTotals, promo_discount: Decimal, fee_fn=None) -> Totals:
    """fee_fn(amount_after_discounts) -> delivery fee. Phase 7 passes the selected shipping method; default is the env rule."""
    promo_discount = min(money(promo_discount), base.merchandise_total)
    payable_goods = base.merchandise_total - promo_discount
    fee = money(fee_fn(payable_goods)) if fee_fn is not None else delivery_fee(payable_goods)
    return Totals(base.subtotal, base.product_discount, promo_discount, money(base.product_discount + promo_discount),
                  fee, money(payable_goods + fee), base.item_count)
