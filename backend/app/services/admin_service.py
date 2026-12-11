import os
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import desc, exists, func, select
from sqlalchemy.orm import Session

from app.models.catalog import Product, ProductColor, ProductSize, ProductVariant
from app.models.engagement import Review
from app.models.order import Order, OrderItem
from app.models.payment import Payment, Refund
from app.models.returns import ReturnRequest
from app.services import admin_users

PAID_STATUSES = ("paid", "partially_refunded", "refunded")
SELLING_STATUSES = ("confirmed", "processing", "shipped", "delivered")
CENT = Decimal("0.01")


def _money(v) -> Decimal:
    return Decimal(str(v or 0)).quantize(CENT)


def low_stock_threshold() -> int:
    return int(os.getenv("LOW_STOCK_THRESHOLD", "5"))


def _since(days: int) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=days)


# ---------------- inventory / sales ----------------
def low_stock_items(db: Session, threshold: int, limit: int | None = None) -> list[dict]:
    items: list[dict] = []
    variants = db.execute(
        select(ProductVariant, Product, ProductColor.name, ProductSize.name)
        .join(Product, Product.id == ProductVariant.product_id)
        .join(ProductColor, ProductColor.id == ProductVariant.color_id)
        .join(ProductSize, ProductSize.id == ProductVariant.size_id)
        .where(Product.status == "active", ProductVariant.stock_quantity <= threshold)).all()
    for v, p, color, size in variants:
        items.append({"product_id": p.id, "product_name": p.name, "sku": v.sku or p.sku, "variant_id": v.id,
                      "color": color, "size": size, "stock_quantity": v.stock_quantity})
    simple = db.scalars(select(Product).where(
        Product.status == "active", Product.stock_quantity <= threshold,
        ~exists().where(ProductVariant.product_id == Product.id))).all()
    for p in simple:
        items.append({"product_id": p.id, "product_name": p.name, "sku": p.sku, "variant_id": None, "color": None,
                      "size": None, "stock_quantity": p.stock_quantity})
    items.sort(key=lambda i: (i["stock_quantity"], i["product_name"], i["variant_id"] or 0))
    return items[:limit] if limit else items


def best_selling(db: Session, days: int, limit: int) -> list[dict]:
    units = func.sum(OrderItem.quantity)
    rows = db.execute(
        select(OrderItem.product_id, func.max(OrderItem.product_name), units, func.sum(OrderItem.line_total))
        .join(Order, Order.id == OrderItem.order_id)
        .where(Order.status.in_(SELLING_STATUSES), Order.created_at >= _since(days), OrderItem.product_id.is_not(None))
        .group_by(OrderItem.product_id).order_by(desc(units), OrderItem.product_id).limit(limit)).all()
    return [{"product_id": r[0], "product_name": r[1], "units_sold": int(r[2]), "revenue": _money(r[3])} for r in rows]


def _sum(db: Session, column, *conds) -> Decimal:
    return _money(db.scalar(select(func.coalesce(func.sum(column), 0)).where(*conds)))


def revenue_totals(db: Session, days: int) -> dict:
    since = _since(days)
    gross = _sum(db, Payment.amount, Payment.status.in_(PAID_STATUSES))
    refunded = _sum(db, Refund.amount, Refund.status == "completed")
    p_gross = _sum(db, Payment.amount, Payment.status.in_(PAID_STATUSES), Payment.paid_at >= since)
    p_refunded = _sum(db, Refund.amount, Refund.status == "completed", Refund.completed_at >= since)
    return {"gross": gross, "refunded": refunded, "net": gross - refunded, "period_gross": p_gross,
            "period_refunded": p_refunded, "period_net": p_gross - p_refunded}


def revenue_series(db: Session, days: int, group: str) -> dict:
    day = func.date(Payment.paid_at)
    rows = db.execute(select(day, func.count(Payment.id), func.sum(Payment.amount))
                      .where(Payment.status.in_(PAID_STATUSES), Payment.paid_at >= _since(days))
                      .group_by(day).order_by(day)).all()
    buckets: "OrderedDict[str, list]" = OrderedDict()
    for d, n, amount in rows:
        key = str(d)[:7] if group == "month" else str(d)[:10]
        b = buckets.setdefault(key, [0, Decimal("0")])
        b[0] += int(n)
        b[1] += _money(amount)
    points = [{"period": k, "payments": v[0], "revenue": v[1]} for k, v in buckets.items()]
    return {"days": days, "group": group, "total": sum((p["revenue"] for p in points), Decimal("0.00")), "points": points}


# ---------------- dashboard ----------------
def dashboard(db: Session, days: int = 30, recent: int = 10, top: int = 5, low_stock_limit: int = 10) -> dict:
    threshold = low_stock_threshold()
    by_status = dict(db.execute(select(Order.status, func.count(Order.id)).group_by(Order.status)).all())
    by_status = {k: int(v) for k, v in by_status.items()}
    orders = db.scalars(select(Order).order_by(Order.id.desc()).limit(recent)).all()
    customers = admin_users.get_many(db, [o.user_id for o in orders])
    all_low = low_stock_items(db, threshold)
    return {
        "period_days": days,
        "low_stock_threshold": threshold,
        "totals": {
            "users": admin_users.count_users(db),
            "products": db.scalar(select(func.count(Product.id))) or 0,
            "active_products": db.scalar(select(func.count(Product.id)).where(Product.status == "active")) or 0,
            "orders": sum(by_status.values()),
        },
        "revenue": revenue_totals(db, days),
        "orders": {"pending": by_status.get("pending", 0), "by_status": by_status,
                   "in_period": db.scalar(select(func.count(Order.id)).where(Order.created_at >= _since(days))) or 0},
        "attention": {
            "pending_orders": by_status.get("pending", 0),
            "payments_awaiting_confirmation": db.scalar(select(func.count(Payment.id)).where(
                Payment.status == "awaiting_confirmation")) or 0,
            "pending_returns": db.scalar(select(func.count(ReturnRequest.id)).where(ReturnRequest.status == "requested")) or 0,
            "pending_reviews": db.scalar(select(func.count(Review.id)).where(Review.status == "pending")) or 0,
            "open_refunds": db.scalar(select(func.count(Refund.id)).where(Refund.status == "pending")) or 0,
            "low_stock_items": len(all_low),
        },
        "recent_orders": [{"id": o.id, "order_number": o.order_number, "status": o.status,
                           "payment_status": o.payment_status, "payment_method": o.payment_method, "total": o.total,
                           "currency": o.currency, "created_at": o.created_at, "customer": customers.get(o.user_id)}
                          for o in orders],
        "best_selling": best_selling(db, days, top),
        "low_stock": all_low[:low_stock_limit],
    }


# ---------------- refunds ----------------
def list_refunds(db: Session, status_filter: str | None, page: int, page_size: int):
    conds = []
    if status_filter:
        conds.append(Refund.status == status_filter)
    total = db.scalar(select(func.count(Refund.id)).where(*conds)) or 0
    rows = db.execute(select(Refund, Order.order_number, Payment.reference)
                      .join(Order, Order.id == Refund.order_id).join(Payment, Payment.id == Refund.payment_id)
                      .where(*conds).order_by(Refund.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    items = [{"id": r.id, "payment_id": r.payment_id, "payment_reference": ref, "order_id": r.order_id,
              "order_number": number, "amount": r.amount, "reason": r.reason, "status": r.status,
              "provider_reference": r.provider_reference, "created_at": r.created_at, "completed_at": r.completed_at}
             for r, number, ref in rows]
    return items, total
