
"""Phase 7 tests: shipping methods, shipments/tracking, returns, refunds.

Self-contained (own FastAPI app, auth overridden). Uses TEST_DATABASE_URL (separate Postgres DB) if set,
otherwise in-memory SQLite. Phases 4-6 routers seed the catalog, carts and orders.
"""
import io
import os
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.dependencies import get_current_user
from app.models import (
    address,
    cart as cart_models,
    catalog,
    order as order_models,
    payment as payment_models,
    promo,
    returns as return_models,
    shipping,
)
from app.routers.catalog import router as catalog_router
from app.routers.commerce import router as commerce_router
from app.routers.logistics import router as logistics_router
from app.routers.shopping import router as shopping_router
from app.services import events
from app.services import storage as image_storage
from app.tests.factories import seed_postgres_api_rows
from app.utils.error_handlers import register_exception_handlers

B = "/api/v1"
ADMIN = SimpleNamespace(id=99, is_admin=True)
ALICE = SimpleNamespace(id=1, is_admin=False)
BOB = SimpleNamespace(id=2, is_admin=False)

ADDR = {
    "first_name": "Zohaib",
    "last_name": "Tariq",
    "street_address": "House 12, Street 4",
    "city": "Islamabad",
    "country_id": 1,
    "postal_code": "44000",
    "phone": "+92 300 1234567",
}

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64

TABLES = [
    m.__table__
    for m in [
        catalog.Category,
        catalog.Brand,
        catalog.ProductColor,
        catalog.ProductSize,
        catalog.Product,
        catalog.ProductImage,
        catalog.ProductVariant,
        promo.PromoCode,
        promo.PromoCodeUsage,
        cart_models.Cart,
        cart_models.CartItem,
        cart_models.Wishlist,
        cart_models.WishlistItem,
        address.Address,
        order_models.Order,
        order_models.OrderItem,
        order_models.OrderStatusHistory,
        payment_models.PaymentMethod,
        payment_models.Payment,
        payment_models.PaymentWebhookEvent,
        payment_models.Refund,
        shipping.ShippingMethod,
        shipping.Shipment,
        shipping.ShipmentTracking,
        return_models.ReturnRequest,
        return_models.ReturnItem,
        return_models.ReturnImage,
    ]
]


@pytest.fixture()
def env(monkeypatch, tmp_path):
    for k, v in {
        "DELIVERY_FEE": "15.00",
        "FREE_DELIVERY_THRESHOLD": "200.00",
        "CURRENCY": "USD",
        "RETURN_WINDOW_DAYS": "14",
        "COURIER_TRACKING_URL_TEMPLATE": "https://track.example.com/{tracking_number}",
    }.items():
        monkeypatch.setenv(k, v)

    from app.utils import storage

    upload_dir = tmp_path / "uploads"
    monkeypatch.setattr(storage, "UPLOAD_DIR", upload_dir)
    monkeypatch.setattr(image_storage.settings, "UPLOAD_DIR", upload_dir)
    monkeypatch.setattr(image_storage.settings, "BACKEND_URL", "")
    monkeypatch.setattr(
        image_storage,
        "get_storage",
        lambda: image_storage.LocalStorage(),
    )

    events.clear_subscribers()

    url = os.getenv("TEST_DATABASE_URL", "sqlite://")
    sqlite = url.startswith("sqlite")
    kwargs = (
        {"connect_args": {"check_same_thread": False}, "poolclass": StaticPool}
        if sqlite
        else {}
    )
    engine = create_engine(url, **kwargs)

    if sqlite:
        Base.metadata.drop_all(engine, tables=TABLES)
        Base.metadata.create_all(engine, tables=TABLES)
        with engine.begin() as c:
            c.execute(text("DROP TABLE IF EXISTS countries"))
            c.execute(
                text("CREATE TABLE countries (id INTEGER PRIMARY KEY, name VARCHAR)")
            )
            c.execute(
                text("INSERT INTO countries (id, name) VALUES (1, 'Pakistan')")
            )
    else:
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
        seed_postgres_api_rows(engine)

    Session = sessionmaker(bind=engine, expire_on_commit=False)

    def _db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app = FastAPI()
    register_exception_handlers(app)
    for r in (catalog_router, shopping_router, commerce_router, logistics_router):
        app.include_router(r, prefix=B)

    app.dependency_overrides[get_db] = _db
    state = SimpleNamespace(user=ADMIN)
    app.dependency_overrides[get_current_user] = lambda: state.user
    c = TestClient(app)

    class Env:
        client = c
        Sess = Session

        @staticmethod
        def as_(u):
            state.user = u
            return c

    yield Env

    if sqlite:
        Base.metadata.drop_all(engine, tables=TABLES)


def ok(r, code=None):
    assert (r.status_code == code) if code else (r.status_code < 300), r.text
    return r


def seed(env):
    c = env.as_(ADMIN)
    cat = ok(c.post(f"{B}/categories", json={"name": "Tees"})).json()
    red = ok(c.post(f"{B}/products/colors", json={"name": "Red"})).json()
    s = ok(c.post(f"{B}/products/sizes", json={"name": "S", "sort_order": 1})).json()

    tee = ok(c.post(f"{B}/products", json={
        "name": "Basic Tee",
        "price": "50.00",
        "discounted_price": "40.00",
        "sku": "TEE-001",
        "category_id": cat["id"],
        "variants": [
            {
                "color_id": red["id"],
                "size_id": s["id"],
                "stock_quantity": 10,
            }
        ],
    })).json()

    cap = ok(c.post(f"{B}/products", json={
        "name": "Plain Cap",
        "price": "20.00",
        "sku": "CAP-001",
        "category_id": cat["id"],
        "stock_quantity": 5,
    })).json()

    return SimpleNamespace(tee=tee, cap=cap, red=red["id"], s=s["id"])


def order_for(
    env,
    d,
    user=ALICE,
    tee=2,
    cap=1,
    method="cod",
    shipping_method=None,
    promo_code=None,
):
    c = env.as_(user)

    if not c.get(f"{B}/addresses").json():
        ok(c.post(f"{B}/addresses", json=ADDR), 201)

    if tee:
        ok(c.post(f"{B}/cart/items", json={
            "product_id": d.tee["id"],
            "quantity": tee,
            "color_id": d.red,
            "size_id": d.s,
        }))

    if cap:
        ok(c.post(f"{B}/cart/items", json={
            "product_id": d.cap["id"],
            "quantity": cap,
        }))

    if promo_code:
        ok(c.post(f"{B}/cart/promo", json={"code": promo_code}))

    body = {"payment_method": method}
    if shipping_method:
        body["shipping_method"] = shipping_method

    return ok(c.post(f"{B}/checkout/place-order", json=body), 201).json()


def ship_and_deliver(env, order_id):
    """COD order: confirm -> shipment events -> delivered."""
    ok(env.as_(ADMIN).patch(
        f"{B}/orders/{order_id}/status",
        json={"status": "confirmed"},
    ))
    ok(env.as_(ADMIN).post(
        f"{B}/shipments/admin/order/{order_id}/events",
        json={"status": "shipped"},
    ), 201)

    return ok(env.as_(ADMIN).post(
        f"{B}/shipments/admin/order/{order_id}/events",
        json={"status": "delivered"},
    ), 201).json()


def age_delivery(env, order_id, days):
    """Pretend the order was delivered `days` ago."""
    with env.Sess() as db:
        row = db.scalar(select(order_models.OrderStatusHistory).where(
            order_models.OrderStatusHistory.order_id == order_id,
            order_models.OrderStatusHistory.to_status == "delivered",
        ))
        row.created_at = datetime.now(timezone.utc) - timedelta(days=days)
        db.commit()


# ======================= SHIPPING METHODS =======================

def test_default_method_from_env_until_admin_configures(env):
    d = seed(env)
    m = ok(env.as_(ALICE).get(f"{B}/shipments/methods")).json()

    assert [(x["code"], x["base_fee"]) for x in m] == [("standard", "15.00")]

    o = order_for(env, d)
    assert o["delivery_fee"] == "15.00"

    sh = env.as_(ALICE).get(f"{B}/shipments/order/{o['id']}").json()
    assert sh["status"] == "pending"
    assert sh["method_code"] == "standard"
    assert sh["shipping_fee"] == "15.00"
    assert sh["estimated_delivery_date"]
    assert sh["tracking_url"] is None


def test_admin_shipping_methods_drive_cart_checkout_and_orders(env):
    d = seed(env)

    body = {
        "code": "standard",
        "name": "Standard",
        "base_fee": "10.00",
        "free_threshold": "100.00",
        "min_days": 3,
        "max_days": 6,
    }

    ok(env.as_(ALICE).post(f"{B}/shipments/methods", json=body), 403)

    std = ok(env.as_(ADMIN).post(
        f"{B}/shipments/methods",
        json=body,
    ), 201).json()

    assert std["is_default"] is True

    exp = ok(env.as_(ADMIN).post(
        f"{B}/shipments/methods",
        json={
            "code": "express",
            "name": "Express",
            "base_fee": "25.00",
            "min_days": 1,
            "max_days": 2,
        },
    ), 201).json()

    ok(env.as_(ADMIN).post(f"{B}/shipments/methods", json=body), 409)
    ok(env.as_(ADMIN).post(
        f"{B}/shipments/methods",
        json={**body, "code": "bad", "min_days": 5, "max_days": 2},
    ), 422)
    ok(env.as_(ADMIN).post(
        f"{B}/shipments/methods",
        json={**body, "code": "Bad Code"},
    ), 422)

    c = env.as_(ALICE)
    ok(c.post(f"{B}/addresses", json=ADDR), 201)
    ok(c.post(f"{B}/cart/items", json={
        "product_id": d.cap["id"],
        "quantity": 2,
    }))

    assert c.get(f"{B}/cart").json()["delivery_fee"] == "10.00"

    s = c.get(f"{B}/checkout/summary").json()
    assert {m["code"]: m["fee"] for m in s["shipping_methods"]} == {
        "standard": "10.00",
        "express": "25.00",
    }
    assert s["selected_shipping_method"] == "standard"
    assert s["cart"]["total"] == "50.00"

    s = c.get(
        f"{B}/checkout/summary",
        params={"shipping_method": "express"},
    ).json()

    assert s["cart"]["delivery_fee"] == "25.00"
    assert s["cart"]["total"] == "65.00"

    ok(c.get(
        f"{B}/checkout/summary",
        params={"shipping_method": "teleport"},
    ), 400)

    # Free threshold: goods 120 >= 100.
    ok(c.post(f"{B}/cart/items", json={
        "product_id": d.cap["id"],
        "quantity": 2,
    }))
    ok(c.post(f"{B}/cart/items", json={
        "product_id": d.tee["id"],
        "quantity": 1,
        "color_id": d.red,
        "size_id": d.s,
    }))

    assert c.get(f"{B}/cart").json()["delivery_fee"] == "0.00"

    ok(c.post(
        f"{B}/checkout/place-order",
        json={"payment_method": "cod", "shipping_method": "teleport"},
    ), 400)

    o = ok(c.post(
        f"{B}/checkout/place-order",
        json={"payment_method": "cod", "shipping_method": "express"},
    ), 201).json()

    assert o["delivery_fee"] == "25.00"
    assert o["total"] == "145.00"

    sh = env.as_(ALICE).get(f"{B}/shipments/order/{o['id']}").json()
    assert (sh["method_code"], sh["shipping_fee"]) == ("express", "25.00")

    eta = datetime.now(timezone.utc).date() + timedelta(days=2)
    assert sh["estimated_delivery_date"] == eta.isoformat()

    upd = ok(env.as_(ADMIN).patch(
        f"{B}/shipments/methods/{exp['id']}",
        json={"is_default": True, "base_fee": "30.00"},
    )).json()

    admin_methods = env.as_(ADMIN).get(
        f"{B}/shipments/methods/admin"
    ).json()

    assert upd["is_default"] is True
    assert [m["is_default"] for m in admin_methods] == [False, True]

    ok(env.as_(ADMIN).delete(
        f"{B}/shipments/methods/{exp['id']}"
    ), 409)

    ok(env.as_(ADMIN).patch(
        f"{B}/shipments/methods/{std['id']}",
        json={"is_active": False},
    ))

    assert [
        m["code"]
        for m in env.as_(ALICE).get(f"{B}/shipments/methods").json()
    ] == ["express"]

    ok(env.as_(ALICE).post(
        f"{B}/checkout/place-order",
        json={"payment_method": "cod", "shipping_method": "standard"},
    ), 400)

    assert env.as_(ADMIN).delete(
        f"{B}/shipments/methods/{std['id']}"
    ).status_code == 204


# ======================= SHIPMENTS & TRACKING =======================

def test_tracking_events_keep_order_status_in_sync(env):
    d = seed(env)
    o = order_for(env, d)
    oid = o["id"]

    ok(env.as_(ADMIN).post(
        f"{B}/shipments/admin/order/{oid}/events",
        json={"status": "shipped"},
    ), 409)

    ok(env.as_(ADMIN).patch(
        f"{B}/orders/{oid}/status",
        json={"status": "confirmed"},
    ))

    ok(env.as_(ALICE).post(
        f"{B}/shipments/admin/order/{oid}/events",
        json={"status": "shipped"},
    ), 403)

    upd = ok(env.as_(ADMIN).patch(
        f"{B}/shipments/admin/order/{oid}",
        json={"courier_name": "TCS", "tracking_number": "TCS-998877"},
    )).json()

    assert upd["tracking_url"] == "https://track.example.com/TCS-998877"

    ev = ok(env.as_(ADMIN).post(
        f"{B}/shipments/admin/order/{oid}/events",
        json={
            "status": "shipped",
            "location": "Islamabad hub",
            "description": "Picked up",
        },
    ), 201).json()

    assert ev["status"] == "shipped"
    assert ev["shipped_at"]
    assert ev["order_status"] == "shipped"

    hist = env.as_(ALICE).get(
        f"{B}/orders/{oid}"
    ).json()["status_history"]

    assert [h["to_status"] for h in hist] == [
        "pending",
        "confirmed",
        "processing",
        "shipped",
    ]

    ok(env.as_(ADMIN).post(
        f"{B}/shipments/admin/order/{oid}/events",
        json={"status": "in_transit", "location": "Lahore"},
    ), 201)

    ok(env.as_(ADMIN).post(
        f"{B}/shipments/admin/order/{oid}/events",
        json={"status": "out_for_delivery"},
    ), 201)

    ok(env.as_(ADMIN).post(
        f"{B}/shipments/admin/order/{oid}/events",
        json={"status": "delivery_failed", "description": "Nobody home"},
    ), 201)

    assert env.as_(ALICE).get(
        f"{B}/orders/{oid}"
    ).json()["status"] == "shipped"

    ok(env.as_(ADMIN).post(
        f"{B}/shipments/admin/order/{oid}/events",
        json={"status": "pending"},
    ), 422)

    ok(env.as_(ADMIN).post(
        f"{B}/shipments/admin/order/{oid}/events",
        json={"status": "teleported"},
    ), 422)

    done = ok(env.as_(ADMIN).post(
        f"{B}/shipments/admin/order/{oid}/events",
        json={"status": "delivered"},
    ), 201).json()

    assert done["delivered_at"]
    assert done["order_status"] == "delivered"
    assert len(done["events"]) == 5

    order = env.as_(ALICE).get(f"{B}/orders/{oid}").json()
    assert order["status"] == "delivered"
    assert order["payment_status"] == "paid"

    ok(env.as_(ADMIN).post(
        f"{B}/shipments/admin/order/{oid}/events",
        json={"status": "in_transit"},
    ), 409)

    ok(env.as_(ADMIN).patch(
        f"{B}/shipments/admin/order/{oid}",
        json={"courier_name": "X"},
    ), 409)

    mine = env.as_(ALICE).get(
        f"{B}/shipments/order/{oid}"
    ).json()

    assert [e["status"] for e in mine["events"]] == [
        "shipped",
        "in_transit",
        "out_for_delivery",
        "delivery_failed",
        "delivered",
    ]

    assert env.as_(ALICE).get(
        f"{B}/shipments/track/TCS-998877"
    ).json()["order_id"] == oid

    ok(env.as_(BOB).get(f"{B}/shipments/track/TCS-998877"), 404)
    ok(env.as_(BOB).get(f"{B}/shipments/order/{oid}"), 404)

    lst = env.as_(ADMIN).get(
        f"{B}/shipments/admin/list",
        params={"status": "delivered"},
    ).json()

    assert lst["total"] == 1

    assert env.as_(ADMIN).get(
        f"{B}/shipments/admin/list",
        params={"q": "998877"},
    ).json()["total"] == 1

    ok(env.as_(ALICE).get(f"{B}/shipments/admin/list"), 403)


def test_cancelled_order_cannot_be_shipped_and_shows_cancelled(env):
    d = seed(env)
    o = order_for(env, d)

    ok(env.as_(ALICE).post(f"{B}/orders/{o['id']}/cancel"))

    sh = env.as_(ALICE).get(
        f"{B}/shipments/order/{o['id']}"
    ).json()

    assert sh["status"] == "cancelled"

    ok(env.as_(ADMIN).post(
        f"{B}/shipments/admin/order/{o['id']}/events",
        json={"status": "shipped"},
    ), 409)


def test_returned_to_sender_marks_order_returned(env):
    d = seed(env)
    o = order_for(env, d)

    ok(env.as_(ADMIN).patch(
        f"{B}/orders/{o['id']}/status",
        json={"status": "confirmed"},
    ))

    ok(env.as_(ADMIN).post(
        f"{B}/shipments/admin/order/{o['id']}/events",
        json={"status": "shipped"},
    ), 201)

    r = ok(env.as_(ADMIN).post(
        f"{B}/shipments/admin/order/{o['id']}/events",
        json={"status": "returned_to_sender"},
    ), 201).json()

    assert r["order_status"] == "returned"


def test_shipment_events_are_published(env):
    d = seed(env)
    o = order_for(env, d)
    got = []

    events.subscribe(
        "shipment.status_changed",
        lambda **kw: got.append(("ship", kw["status"])),
    )
    events.subscribe(
        "order.status_changed",
        lambda **kw: got.append(("order", kw["to_status"])),
    )

    ok(env.as_(ADMIN).patch(
        f"{B}/orders/{o['id']}/status",
        json={"status": "confirmed"},
    ))

    ok(env.as_(ADMIN).post(
        f"{B}/shipments/admin/order/{o['id']}/events",
        json={"status": "shipped"},
    ), 201)

    assert ("ship", "shipped") in got
    assert ("order", "shipped") in got


# ======================= RETURNS =======================

def test_policy_and_eligibility(env):
    d = seed(env)

    pol = ok(env.client.get(f"{B}/returns/policy")).json()
    assert pol["window_days"] == 14
    assert "size_issue" in pol["reasons"]

    o = order_for(env, d)

    e = env.as_(ALICE).get(
        f"{B}/returns/eligibility/{o['id']}"
    ).json()

    assert e["eligible"] is False
    assert "delivered" in e["reason"]

    ship_and_deliver(env, o["id"])

    e = env.as_(ALICE).get(
        f"{B}/returns/eligibility/{o['id']}"
    ).json()

    assert e["eligible"] is True
    assert e["return_deadline"]
    assert sorted(i["returnable"] for i in e["items"]) == [1, 2]

    ok(env.as_(BOB).get(
        f"{B}/returns/eligibility/{o['id']}"
    ), 404)

    age_delivery(env, o["id"], 30)

    e = env.as_(ALICE).get(
        f"{B}/returns/eligibility/{o['id']}"
    ).json()

    assert e["eligible"] is False
    assert "window" in e["reason"]


def test_return_request_validation(env):
    d = seed(env)
    o = order_for(env, d)

    tee = next(i for i in o["items"] if i["product_name"] == "Basic Tee")
    cap = next(i for i in o["items"] if i["product_name"] == "Plain Cap")

    body = {
        "order_id": o["id"],
        "reason": "size_issue",
        "items": [{"order_item_id": tee["id"], "quantity": 1}],
    }

    ok(env.as_(ALICE).post(f"{B}/returns", json=body), 409)

    ship_and_deliver(env, o["id"])
    c = env.as_(ALICE)

    ok(c.post(f"{B}/returns", json={**body, "reason": "nope"}), 422)
    ok(c.post(f"{B}/returns", json={**body, "items": []}), 422)

    ok(c.post(
        f"{B}/returns",
        json={
            **body,
            "items": [{"order_item_id": 9999, "quantity": 1}],
        },
    ), 422)

    ok(c.post(
        f"{B}/returns",
        json={
            **body,
            "items": [{"order_item_id": tee["id"], "quantity": 3}],
        },
    ), 409)

    dup = [{"order_item_id": tee["id"], "quantity": 1}] * 2
    ok(c.post(f"{B}/returns", json={**body, "items": dup}), 422)

    ok(env.as_(BOB).post(f"{B}/returns", json=body), 404)
    c = env.as_(ALICE)

    r = ok(c.post(
        f"{B}/returns",
        json={**body, "description": "Too small"},
    ), 201).json()

    assert r["status"] == "requested"
    assert r["return_number"].startswith("RET-")
    assert r["estimated_refund"] == "40.00"
    assert r["items"][0]["product_name"] == "Basic Tee"
    assert r["order_number"] == o["order_number"]

    ok(c.post(
        f"{B}/returns",
        json={
            **body,
            "items": [{"order_item_id": tee["id"], "quantity": 2}],
        },
    ), 409)

    ok(c.post(
        f"{B}/returns",
        json={
            **body,
            "items": [
                {"order_item_id": tee["id"], "quantity": 1},
                {"order_item_id": cap["id"], "quantity": 1},
            ],
        },
    ), 201)

    age_delivery(env, o["id"], 20)

    ok(env.as_(ALICE).post(
        f"{B}/returns",
        json={
            **body,
            "items": [{"order_item_id": cap["id"], "quantity": 1}],
        },
    ), 409)


def test_return_images_and_customer_cancel(env):
    d = seed(env)
    o = order_for(env, d)
    ship_and_deliver(env, o["id"])

    item = o["items"][0]

    r = ok(env.as_(ALICE).post(
        f"{B}/returns",
        json={
            "order_id": o["id"],
            "reason": "defective",
            "items": [{"order_item_id": item["id"], "quantity": 1}],
        },
    ), 201).json()

    url = f"{B}/returns/{r['id']}/images"
    c = env.as_(ALICE)

    out = ok(c.post(
        url,
        files=[("files", ("a.png", io.BytesIO(PNG), "image/png"))],
    ), 201).json()

    assert out["images"][0]["url"].endswith(".png") and "/uploads/returns/" in out["images"][0]["url"]

    ok(c.post(
        url,
        files=[("files", ("a.txt", io.BytesIO(b"hello"), "text/plain"))],
    ), 415)

    ok(c.post(
        url,
        files=[("files", ("fake.png", io.BytesIO(b"not an image"), "image/png"))],
    ), 415)

    five = [
        ("files", (f"{i}.png", io.BytesIO(PNG), "image/png"))
        for i in range(5)
    ]

    ok(c.post(url, files=five), 400)

    ok(env.as_(BOB).post(
        url,
        files=[("files", ("a.png", io.BytesIO(PNG), "image/png"))],
    ), 404)

    ok(env.as_(BOB).get(f"{B}/returns/{r['id']}"), 404)
    ok(env.as_(BOB).post(f"{B}/returns/{r['id']}/cancel"), 404)

    assert ok(env.as_(ALICE).post(
        f"{B}/returns/{r['id']}/cancel"
    )).json()["status"] == "cancelled"

    ok(env.as_(ALICE).post(
        f"{B}/returns/{r['id']}/cancel"
    ), 409)

    ok(env.as_(ALICE).post(
        url,
        files=[("files", ("a.png", io.BytesIO(PNG), "image/png"))],
    ), 409)

    ok(env.as_(ALICE).post(
        f"{B}/returns",
        json={
            "order_id": o["id"],
            "reason": "defective",
            "items": [{"order_item_id": item["id"], "quantity": 1}],
        },
    ), 201)

    assert env.as_(ALICE).get(
        f"{B}/returns",
        params={"status": "cancelled"},
    ).json()["total"] == 1


def test_admin_return_flow_with_refund_restock_and_order_status(env):
    d = seed(env)
    o = order_for(env, d)

    ship_and_deliver(env, o["id"])

    tee = next(i for i in o["items"] if i["product_name"] == "Basic Tee")
    cap = next(i for i in o["items"] if i["product_name"] == "Plain Cap")

    stock_after_sale = (8, 4)

    def stock():
        with env.Sess() as db:
            return (
                db.scalar(select(catalog.ProductVariant.stock_quantity)),
                db.get(catalog.Product, d.cap["id"]).stock_quantity,
            )

    assert stock() == stock_after_sale

    r1 = ok(env.as_(ALICE).post(
        f"{B}/returns",
        json={
            "order_id": o["id"],
            "reason": "size_issue",
            "items": [{"order_item_id": tee["id"], "quantity": 1}],
        },
    ), 201).json()

    ok(env.as_(ALICE).post(
        f"{B}/returns/{r1['id']}/approve",
        json={},
    ), 403)

    ok(env.as_(ADMIN).post(
        f"{B}/returns/{r1['id']}/receive",
        json={},
    ), 409)

    ok(env.as_(ADMIN).post(
        f"{B}/returns/{r1['id']}/reject",
        json={"note": "x"},
    ), 422)

    assert ok(env.as_(ADMIN).post(
        f"{B}/returns/{r1['id']}/approve",
        json={"note": "Send it back"},
    )).json()["status"] == "approved"

    ok(env.as_(ADMIN).post(
        f"{B}/returns/{r1['id']}/approve",
        json={},
    ), 409)

    ok(env.as_(ALICE).post(
        f"{B}/returns/{r1['id']}/cancel"
    ), 409)

    got = ok(env.as_(ADMIN).post(
        f"{B}/returns/{r1['id']}/receive",
        json={"restock": True},
    )).json()

    assert got["status"] == "received"
    assert got["refund"]["status"] == "pending"
    assert got["refund"]["amount"] == "40.00"
    assert stock() == (9, 4)

    assert env.as_(ALICE).get(
        f"{B}/orders/{o['id']}"
    ).json()["status"] == "delivered"

    rh = env.as_(ALICE).get(
        f"{B}/returns/refunds/history"
    ).json()

    assert rh["total"] == 1
    assert rh["items"][0]["amount"] == "40.00"

    ok(env.as_(ADMIN).post(
        f"{B}/returns/{r1['id']}/complete-refund",
        json={"provider_reference": "CASH-1"},
    ))

    fin = env.as_(ALICE).get(
        f"{B}/returns/{r1['id']}"
    ).json()

    assert fin["status"] == "refunded"
    assert fin["refund"]["status"] == "completed"

    assert env.as_(ALICE).get(
        f"{B}/orders/{o['id']}"
    ).json()["payment_status"] == "partially_refunded"

    ok(env.as_(ADMIN).post(
        f"{B}/returns/{r1['id']}/complete-refund",
        json={},
    ), 409)

    assert env.as_(ALICE).get(
        f"{B}/returns",
        params={"status": "refunded"},
    ).json()["total"] == 1

    r2 = ok(env.as_(ALICE).post(
        f"{B}/returns",
        json={
            "order_id": o["id"],
            "reason": "changed_mind",
            "items": [
                {"order_item_id": tee["id"], "quantity": 1},
                {"order_item_id": cap["id"], "quantity": 1},
            ],
        },
    ), 201).json()

    ok(env.as_(ADMIN).post(
        f"{B}/returns/{r2['id']}/approve",
        json={},
    ))

    got = ok(env.as_(ADMIN).post(
        f"{B}/returns/{r2['id']}/receive",
        json={"restock": False},
    )).json()

    assert got["refund"]["amount"] == "60.00"
    assert stock() == (9, 4)

    assert env.as_(ALICE).get(
        f"{B}/orders/{o['id']}"
    ).json()["status"] == "returned"

    ok(env.as_(ADMIN).post(
        f"{B}/returns/{r2['id']}/complete-refund",
        json={},
    ))

    final = env.as_(ALICE).get(
        f"{B}/orders/{o['id']}"
    ).json()

    assert final["status"] == "refunded"
    assert final["payment_status"] == "partially_refunded"

    assert env.as_(ALICE).get(
        f"{B}/returns/eligibility/{o['id']}"
    ).json()["eligible"] is False

    assert env.as_(ADMIN).get(
        f"{B}/returns/admin/list",
        params={"status": "refunded"},
    ).json()["total"] == 2

    assert env.as_(ADMIN).get(
        f"{B}/returns/admin/{r2['id']}"
    ).json()["return_number"] == r2["return_number"]

    ok(env.as_(ALICE).get(f"{B}/returns/admin/list"), 403)


def test_refund_prorates_promo_discount_and_reject_path(env):
    d = seed(env)

    ok(env.as_(ADMIN).post(
        f"{B}/promo-codes",
        json={
            "code": "SAVE10",
            "discount_type": "percentage",
            "discount_value": "10",
        },
    ), 201)

    o = order_for(
        env,
        d,
        tee=2,
        cap=0,
        promo_code="SAVE10",
    )

    assert o["promo_discount"] == "8.00"

    ship_and_deliver(env, o["id"])

    tee = o["items"][0]

    r = ok(env.as_(ALICE).post(
        f"{B}/returns",
        json={
            "order_id": o["id"],
            "reason": "defective",
            "items": [{"order_item_id": tee["id"], "quantity": 1}],
        },
    ), 201).json()

    assert r["estimated_refund"] == "36.00"

    rej = ok(env.as_(ADMIN).post(
        f"{B}/returns/{r['id']}/reject",
        json={"note": "Item shows signs of wear"},
    )).json()

    assert rej["status"] == "rejected"
    assert rej["admin_note"] == "Item shows signs of wear"

    ok(env.as_(ADMIN).post(
        f"{B}/returns/{r['id']}/approve",
        json={},
    ), 409)

    assert env.as_(ALICE).get(
        f"{B}/returns/refunds/history"
    ).json()["total"] == 0


def test_receive_blocked_without_paid_payment_and_balance_checks(env):
    d = seed(env)

    o = order_for(
        env,
        d,
        tee=1,
        cap=0,
        method="bank_transfer",
    )

    tee = o["items"][0]
    pid = o["payment"]["id"]

    ok(env.as_(ALICE).post(
        f"{B}/payments/{pid}/bank-reference",
        json={"transfer_reference": "TRX123456"},
    ))

    ok(env.as_(ADMIN).post(f"{B}/payments/{pid}/confirm"))

    ok(env.as_(ADMIN).post(
        f"{B}/shipments/admin/order/{o['id']}/events",
        json={"status": "shipped"},
    ), 201)

    ok(env.as_(ADMIN).post(
        f"{B}/shipments/admin/order/{o['id']}/events",
        json={"status": "delivered"},
    ), 201)

    r = ok(env.as_(ALICE).post(
        f"{B}/returns",
        json={
            "order_id": o["id"],
            "reason": "other",
            "items": [{"order_item_id": tee["id"], "quantity": 1}],
        },
    ), 201).json()

    ok(env.as_(ADMIN).post(
        f"{B}/returns/{r['id']}/approve",
        json={},
    ))

    pay_total = float(o["total"])

    ok(env.as_(ADMIN).post(
        f"{B}/payments/{pid}/refunds",
        json={"amount": str(round(pay_total - 5, 2))},
    ), 201)

    ok(env.as_(ADMIN).post(
        f"{B}/returns/{r['id']}/receive",
        json={},
    ), 400)


def test_refund_request_for_cancelled_paid_order(env):
    d = seed(env)

    o = order_for(
        env,
        d,
        tee=1,
        cap=0,
        method="bank_transfer",
    )

    pid = o["payment"]["id"]

    ok(env.as_(ALICE).post(
        f"{B}/returns/orders/{o['id']}/refund-request"
    ), 409)

    ok(env.as_(ALICE).post(
        f"{B}/payments/{pid}/bank-reference",
        json={"transfer_reference": "TRX123456"},
    ))

    ok(env.as_(ADMIN).post(f"{B}/payments/{pid}/confirm"))

    ok(env.as_(ALICE).post(
        f"{B}/orders/{o['id']}/cancel",
        json={"reason": "changed my mind"},
    ))

    ok(env.as_(BOB).post(
        f"{B}/returns/orders/{o['id']}/refund-request"
    ), 404)

    rf = ok(env.as_(ALICE).post(
        f"{B}/returns/orders/{o['id']}/refund-request"
    ), 201).json()

    assert rf["status"] == "pending"
    assert rf["amount"] == o["total"]

    ok(env.as_(ALICE).post(
        f"{B}/returns/orders/{o['id']}/refund-request"
    ), 409)

    ok(env.as_(ADMIN).post(
        f"{B}/payments/refunds/{rf['id']}/complete",
        json={},
    ))

    ok(env.as_(ALICE).post(
        f"{B}/returns/orders/{o['id']}/refund-request"
    ), 409)

    hist = env.as_(ALICE).get(
        f"{B}/returns/refunds/history"
    ).json()

    assert hist["total"] == 1
    assert hist["items"][0]["status"] == "completed"

    # Unpaid cancelled COD order has nothing to refund.
    o2 = order_for(env, d, tee=1, cap=0)

    ok(env.as_(ALICE).post(f"{B}/orders/{o2['id']}/cancel"))

    ok(env.as_(ALICE).post(
        f"{B}/returns/orders/{o2['id']}/refund-request"
    ), 409)
