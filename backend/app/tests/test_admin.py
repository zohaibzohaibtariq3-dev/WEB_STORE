"""Phase 9 tests: admin dashboard, reports, refunds list and user management.

Self-contained (own FastAPI app, auth overridden). Runs on in-memory SQLite. User-management tests use their own
`users` table (the adapter is pointed at it), so they do not depend on your Phase 3 schema. With TEST_DATABASE_URL
(Postgres) the dashboard tests run but the user-table tests are skipped.
"""
import os
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import Boolean, Column, DateTime, Integer, MetaData, String, Table, create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.dependencies import get_current_user
from app.models import (address, cart as cart_models, catalog, content, engagement, order as order_models,
                        payment as payment_models, promo, returns as return_models, shipping)
from app.routers.catalog import router as catalog_router
from app.routers.commerce import router as commerce_router
from app.routers.logistics import router as logistics_router
from app.routers.management import router as management_router
from app.routers.shopping import router as shopping_router
from app.routers.site import router as site_router
from app.services import admin_users, events
from app.tests.factories import seed_postgres_api_rows

B = "/api/v1"
IS_SQLITE = os.getenv("TEST_DATABASE_URL", "sqlite://").startswith("sqlite")
ADMIN = SimpleNamespace(id=99, is_admin=True, email="admin@example.com")
ALICE = SimpleNamespace(id=1, is_admin=False, first_name="Alice", last_name="Smith", email="alice@example.com")
BOB = SimpleNamespace(id=2, is_admin=False, email="bob@example.com")
ADDR = {"first_name": "Zohaib", "last_name": "Tariq", "street_address": "House 12, Street 4", "city": "Islamabad",
        "country_id": 1, "postal_code": "44000", "phone": "+92 300 1234567"}

TABLES = [m.__table__ for m in [
    catalog.Category, catalog.Brand, catalog.ProductColor, catalog.ProductSize, catalog.Product, catalog.ProductImage,
    catalog.ProductVariant, promo.PromoCode, promo.PromoCodeUsage, cart_models.Cart, cart_models.CartItem,
    cart_models.Wishlist, cart_models.WishlistItem, address.Address, order_models.Order, order_models.OrderItem,
    order_models.OrderStatusHistory, payment_models.PaymentMethod, payment_models.Payment,
    payment_models.PaymentWebhookEvent, payment_models.Refund, shipping.ShippingMethod, shipping.Shipment,
    shipping.ShipmentTracking, return_models.ReturnRequest, return_models.ReturnItem, return_models.ReturnImage,
    engagement.Review, engagement.ReviewImage, engagement.Notification, engagement.NewsletterSubscriber,
    content.Faq, content.WebsiteContent]]

_meta = MetaData()
TEST_USERS = Table("users", _meta, Column("id", Integer, primary_key=True), Column("email", String),
                   Column("username", String), Column("first_name", String), Column("last_name", String),
                   Column("phone", String), Column("is_active", Boolean), Column("role", String),
                   Column("created_at", DateTime), Column("password_hash", String))


@pytest.fixture()
def env(monkeypatch, tmp_path):
    for k, v in {"DELIVERY_FEE": "15.00", "FREE_DELIVERY_THRESHOLD": "200.00", "CURRENCY": "USD",
                 "REVIEW_MODERATION": "off", "LOW_STOCK_THRESHOLD": "5"}.items():
        monkeypatch.setenv(k, v)
    from app.utils import storage
    monkeypatch.setattr(storage, "UPLOAD_DIR", tmp_path / "uploads")
    url = os.getenv("TEST_DATABASE_URL", "sqlite://")
    kwargs = {"connect_args": {"check_same_thread": False}, "poolclass": StaticPool} if IS_SQLITE else {}
    engine = create_engine(url, **kwargs)
    if IS_SQLITE:
        Base.metadata.drop_all(engine, tables=TABLES)
        Base.metadata.create_all(engine, tables=TABLES)
        with engine.begin() as c:
            c.execute(text("DROP TABLE IF EXISTS countries"))
            c.execute(text("CREATE TABLE countries (id INTEGER PRIMARY KEY, name VARCHAR)"))
            c.execute(text("INSERT INTO countries (id, name) VALUES (1, 'Pakistan')"))
            c.execute(text("DROP TABLE IF EXISTS users"))
        TEST_USERS.create(engine)
        with engine.begin() as c:
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            c.execute(TEST_USERS.insert(), [
                {"id": 1, "email": "alice@example.com", "username": "alice", "first_name": "Alice", "last_name": "Smith",
                 "phone": "+1 555 0101", "is_active": True, "role": "customer", "created_at": now, "password_hash": "SECRET-HASH-1"},
                {"id": 2, "email": "bob@example.com", "username": "bobby", "first_name": "Bob", "last_name": None,
                 "phone": None, "is_active": True, "role": "customer", "created_at": now, "password_hash": "SECRET-HASH-2"},
                {"id": 99, "email": "admin@example.com", "username": "root", "first_name": "Ada", "last_name": "Min",
                 "phone": None, "is_active": True, "role": "admin", "created_at": now, "password_hash": "SECRET-HASH-3"}])
        monkeypatch.setattr(admin_users, "users_table", lambda: TEST_USERS)
        monkeypatch.setattr(admin_users, "roles_table", lambda: None)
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

    events.clear_subscribers()
    app = FastAPI()
    for r in (catalog_router, shopping_router, commerce_router, logistics_router, site_router, management_router):
        app.include_router(r, prefix=B)
    app.dependency_overrides[get_db] = _db
    state = SimpleNamespace(user=ADMIN)
    app.dependency_overrides[get_current_user] = lambda: state.user
    c = TestClient(app)

    class Env:
        client = c
        Sess = Session
        engine_ = engine

        @staticmethod
        def as_(u):
            state.user = u
            return c

    yield Env
    if IS_SQLITE:
        Base.metadata.drop_all(engine, tables=TABLES)
        with engine.begin() as c2:
            c2.execute(text("DROP TABLE IF EXISTS users"))


def ok(r, code=None):
    assert (r.status_code == code) if code else (r.status_code < 300), r.text
    return r


def seed(env):
    c = env.as_(ADMIN)
    cat = ok(c.post(f"{B}/categories", json={"name": "Tees"})).json()
    red = ok(c.post(f"{B}/products/colors", json={"name": "Red"})).json()
    s = ok(c.post(f"{B}/products/sizes", json={"name": "S", "sort_order": 1})).json()
    tee = ok(c.post(f"{B}/products", json={
        "name": "Basic Tee", "price": "50.00", "sku": "TEE-001", "category_id": cat["id"],
        "variants": [{"color_id": red["id"], "size_id": s["id"], "stock_quantity": 10}]})).json()
    cap = ok(c.post(f"{B}/products", json={"name": "Plain Cap", "price": "20.00", "sku": "CAP-001",
                                          "category_id": cat["id"], "stock_quantity": 5})).json()
    return SimpleNamespace(tee=tee, cap=cap, red=red["id"], s=s["id"])


def place(env, d, user, tee=0, cap=0, method="cod"):
    c = env.as_(user)
    if not c.get(f"{B}/addresses").json():
        ok(c.post(f"{B}/addresses", json=ADDR), 201)
    if tee:
        ok(c.post(f"{B}/cart/items", json={"product_id": d.tee["id"], "quantity": tee, "color_id": d.red, "size_id": d.s}))
    if cap:
        ok(c.post(f"{B}/cart/items", json={"product_id": d.cap["id"], "quantity": cap}))
    return ok(c.post(f"{B}/checkout/place-order", json={"payment_method": method}), 201).json()


def deliver(env, order_id):
    ok(env.as_(ADMIN).patch(f"{B}/orders/{order_id}/status", json={"status": "confirmed"}))
    ok(env.as_(ADMIN).post(f"{B}/shipments/admin/order/{order_id}/events", json={"status": "shipped"}), 201)
    ok(env.as_(ADMIN).post(f"{B}/shipments/admin/order/{order_id}/events", json={"status": "delivered"}), 201)


def dash(env, **params):
    return ok(env.as_(ADMIN).get(f"{B}/admin/dashboard", params=params)).json()


# ======================= access control =======================
def test_every_admin_endpoint_rejects_customers(env):
    c = env.as_(ALICE)
    for path in ("/admin/dashboard", "/admin/dashboard/revenue", "/admin/products/best-selling", "/admin/products/low-stock",
                 "/admin/refunds", "/admin/users", "/admin/users/1"):
        assert c.get(f"{B}{path}").status_code == 403, path
    assert c.patch(f"{B}/admin/users/2/status", json={"is_active": False}).status_code == 403
    assert c.patch(f"{B}/admin/users/2/role", json={"role": "admin"}).status_code == 403


# ======================= dashboard =======================
def test_dashboard_on_empty_store(env):
    d = dash(env)
    assert d["totals"]["products"] == 0 and d["totals"]["orders"] == 0 and d["recent_orders"] == []
    assert d["revenue"]["gross"] == "0.00" and d["best_selling"] == [] and d["low_stock"] == []
    assert d["attention"] == {"pending_orders": 0, "payments_awaiting_confirmation": 0, "pending_returns": 0,
                              "pending_reviews": 0, "open_refunds": 0, "low_stock_items": 0}


def test_dashboard_reflects_real_activity(env, monkeypatch):
    d = seed(env)
    o1 = place(env, d, ALICE, tee=2, cap=1)                            # 100 + 20 + 15 delivery = 135, COD
    deliver(env, o1["id"])                                             # -> paid on delivery
    o2 = place(env, d, BOB, cap=1, method="bank_transfer")             # 35, awaiting transfer
    ok(env.as_(BOB).post(f"{B}/payments/{o2['payment']['id']}/bank-reference", json={"transfer_reference": "TRX123456"}))
    place(env, d, ALICE, cap=1)                                        # pending COD order
    monkeypatch.setenv("REVIEW_MODERATION", "on")
    ok(env.as_(ALICE).post(f"{B}/reviews", json={"product_id": d.tee["id"], "rating": 5, "title": "Good"}), 201)
    tee_item = next(i for i in o1["items"] if i["product_name"] == "Basic Tee")
    ret = ok(env.as_(ALICE).post(f"{B}/returns", json={"order_id": o1["id"], "reason": "size_issue",
             "items": [{"order_item_id": tee_item["id"], "quantity": 1}]}), 201).json()

    a = dash(env)
    assert a["totals"] == {"users": 3, "products": 2, "active_products": 2, "orders": 3}
    assert a["revenue"]["gross"] == "135.00" and a["revenue"]["net"] == "135.00" and a["revenue"]["period_gross"] == "135.00"
    assert a["orders"]["by_status"] == {"delivered": 1, "pending": 2} and a["orders"]["pending"] == 2 and a["orders"]["in_period"] == 3
    assert a["attention"] == {"pending_orders": 2, "payments_awaiting_confirmation": 1, "pending_returns": 1,
                              "pending_reviews": 1, "open_refunds": 0, "low_stock_items": 1}
    assert [r["order_number"] for r in a["recent_orders"]][0] != o1["order_number"]       # newest first
    assert a["recent_orders"][-1]["customer"] == {"id": 1, "email": "alice@example.com", "name": "Alice Smith"}
    assert [(b["product_name"], b["units_sold"], b["revenue"]) for b in a["best_selling"]] == [
        ("Basic Tee", 2, "100.00"), ("Plain Cap", 1, "20.00")]                            # only fulfilled orders count
    assert a["low_stock"] == [{"product_id": d.cap["id"], "product_name": "Plain Cap", "sku": "CAP-001", "variant_id": None,
                               "color": None, "size": None, "stock_quantity": 2}]
    # refund flow moves money figures and the "attention" counters
    ok(env.as_(ADMIN).post(f"{B}/returns/{ret['id']}/approve", json={}))
    ok(env.as_(ADMIN).post(f"{B}/returns/{ret['id']}/receive", json={"restock": True}))
    b = dash(env)
    assert b["attention"]["open_refunds"] == 1 and b["attention"]["pending_returns"] == 0
    refund_id = env.as_(ADMIN).get(f"{B}/admin/refunds", params={"status": "pending"}).json()["items"][0]["id"]
    ok(env.as_(ADMIN).post(f"{B}/payments/refunds/{refund_id}/complete", json={"provider_reference": "CASH-1"}))
    c = dash(env)
    assert c["revenue"]["refunded"] == "50.00" and c["revenue"]["net"] == "85.00" and c["revenue"]["period_net"] == "85.00"
    assert c["attention"]["open_refunds"] == 0
    # the window only affects period figures
    assert dash(env, days=1)["period_days"] == 1
    ok(env.as_(ADMIN).get(f"{B}/admin/dashboard", params={"days": 0}), 422)
    ok(env.as_(ADMIN).get(f"{B}/admin/dashboard", params={"days": 400}), 422)


def test_revenue_series(env):
    d = seed(env)
    o = place(env, d, ALICE, tee=1, cap=1)                              # 50 + 20 + 15 = 85
    deliver(env, o["id"])
    today = datetime.now(timezone.utc).date().isoformat()
    day = ok(env.as_(ADMIN).get(f"{B}/admin/dashboard/revenue", params={"days": 7})).json()
    assert day["group"] == "day" and day["total"] == "85.00"
    assert day["points"] == [{"period": today, "payments": 1, "revenue": "85.00"}]
    month = ok(env.as_(ADMIN).get(f"{B}/admin/dashboard/revenue", params={"days": 30, "group": "month"})).json()
    assert month["points"][0]["period"] == today[:7] and month["points"][0]["revenue"] == "85.00"
    ok(env.as_(ADMIN).get(f"{B}/admin/dashboard/revenue", params={"group": "year"}), 422)
    ok(env.as_(ADMIN).get(f"{B}/admin/dashboard/revenue", params={"days": 0}), 422)


def test_low_stock_and_best_selling_endpoints(env):
    d = seed(env)
    a = env.as_(ADMIN)
    assert [i["product_name"] for i in a.get(f"{B}/admin/products/low-stock").json()] == ["Plain Cap"]      # stock 5 <= 5
    both = env.as_(ADMIN).get(f"{B}/admin/products/low-stock", params={"threshold": 10}).json()
    assert [(i["product_name"], i["variant_id"] is not None, i["color"], i["size"], i["stock_quantity"]) for i in both] == [
        ("Plain Cap", False, None, None, 5), ("Basic Tee", True, "Red", "S", 10)]
    assert env.as_(ADMIN).get(f"{B}/admin/products/low-stock", params={"threshold": 0}).json() == []
    assert len(env.as_(ADMIN).get(f"{B}/admin/products/low-stock", params={"threshold": 10, "limit": 1}).json()) == 1
    ok(env.as_(ADMIN).patch(f"{B}/products/{d.cap['id']}", json={"status": "archived"}))
    assert env.as_(ADMIN).get(f"{B}/admin/products/low-stock").json() == []                                 # archived hidden
    o = place(env, d, ALICE, tee=3)
    deliver(env, o["id"])
    top = env.as_(ADMIN).get(f"{B}/admin/products/best-selling", params={"days": 30, "limit": 1}).json()
    assert top == [{"product_id": d.tee["id"], "product_name": "Basic Tee", "units_sold": 3, "revenue": "150.00"}]
    ok(env.as_(ADMIN).get(f"{B}/admin/products/best-selling", params={"limit": 0}), 422)


def test_refund_list(env):
    d = seed(env)
    o = place(env, d, ALICE, tee=1, method="bank_transfer")
    pid = o["payment"]["id"]
    ok(env.as_(ALICE).post(f"{B}/payments/{pid}/bank-reference", json={"transfer_reference": "TRX123456"}))
    ok(env.as_(ADMIN).post(f"{B}/payments/{pid}/confirm"))
    r = ok(env.as_(ADMIN).post(f"{B}/payments/{pid}/refunds", json={"amount": "20.00", "reason": "Goodwill"}), 201).json()
    lst = env.as_(ADMIN).get(f"{B}/admin/refunds").json()
    assert lst["total"] == 1 and lst["items"][0]["order_number"] == o["order_number"] and lst["items"][0]["payment_reference"]
    assert lst["items"][0]["status"] == "pending" and lst["items"][0]["amount"] == "20.00"
    assert env.as_(ADMIN).get(f"{B}/admin/refunds", params={"status": "completed"}).json()["total"] == 0
    ok(env.as_(ADMIN).post(f"{B}/payments/refunds/{r['id']}/complete", json={}))
    assert env.as_(ADMIN).get(f"{B}/admin/refunds", params={"status": "completed"}).json()["total"] == 1
    ok(env.as_(ADMIN).get(f"{B}/admin/refunds", params={"status": "bogus"}), 422)


# ======================= users =======================
@pytest.mark.skipif(not IS_SQLITE, reason="uses a stand-in users table (SQLite only)")
def test_user_listing_search_filters_and_privacy(env):
    c = env.as_(ADMIN)
    page = c.get(f"{B}/admin/users").json()
    assert page["total"] == 3 and [u["id"] for u in page["items"]] == [99, 2, 1]
    assert "password_hash" not in str(page) and "SECRET-HASH" not in str(page)
    assert c.get(f"{B}/admin/users", params={"q": "ali"}).json()["total"] == 1
    assert c.get(f"{B}/admin/users", params={"q": "bobby"}).json()["items"][0]["email"] == "bob@example.com"
    assert c.get(f"{B}/admin/users", params={"role": "admin"}).json()["items"][0]["username"] == "root"
    assert c.get(f"{B}/admin/users", params={"role": "customer"}).json()["total"] == 2
    assert c.get(f"{B}/admin/users", params={"is_active": False}).json()["total"] == 0
    assert c.get(f"{B}/admin/users", params={"page": 2, "page_size": 2}).json()["items"][0]["id"] == 1
    ok(c.get(f"{B}/admin/users", params={"role": "superhero"}), 422)
    u = c.get(f"{B}/admin/users/1").json()
    assert u["role"] == "customer" and u["is_active"] is True and "password_hash" not in u
    ok(c.get(f"{B}/admin/users/12345"), 404)
    ok(c.get(f"{B}/admin/users/not-a-number"), 404)


@pytest.mark.skipif(not IS_SQLITE, reason="uses a stand-in users table (SQLite only)")
def test_user_detail_stats(env):
    d = seed(env)
    o = place(env, d, ALICE, tee=1, cap=1)                              # 85
    deliver(env, o["id"])
    place(env, d, ALICE, cap=1)                                         # pending, not counted as spent
    ok(env.as_(ALICE).post(f"{B}/reviews", json={"product_id": d.tee["id"], "rating": 4}), 201)
    s = env.as_(ADMIN).get(f"{B}/admin/users/1").json()["stats"]
    assert (s["orders"], s["total_spent"], s["reviews"], s["returns"]) == (2, "85.00", 1, 0) and s["last_order_at"]
    z = env.as_(ADMIN).get(f"{B}/admin/users/2").json()["stats"]
    assert (z["orders"], z["total_spent"], z["last_order_at"]) == (0, "0.00", None)


@pytest.mark.skipif(not IS_SQLITE, reason="uses a stand-in users table (SQLite only)")
def test_activate_deactivate_and_role_changes(env):
    c = env.as_(ADMIN)
    off = ok(c.patch(f"{B}/admin/users/2/status", json={"is_active": False})).json()
    assert off["is_active"] is False
    assert env.as_(ADMIN).get(f"{B}/admin/users", params={"is_active": False}).json()["total"] == 1
    assert ok(env.as_(ADMIN).patch(f"{B}/admin/users/2/status", json={"is_active": True})).json()["is_active"] is True
    promoted = ok(env.as_(ADMIN).patch(f"{B}/admin/users/2/role", json={"role": "admin"})).json()
    assert promoted["role"] == "admin"
    assert env.as_(ADMIN).get(f"{B}/admin/users", params={"role": "admin"}).json()["total"] == 2
    assert ok(env.as_(ADMIN).patch(f"{B}/admin/users/2/role", json={"role": "customer"})).json()["role"] == "customer"
    ok(env.as_(ADMIN).patch(f"{B}/admin/users/2/role", json={"role": "owner"}), 422)
    ok(env.as_(ADMIN).patch(f"{B}/admin/users/2/status", json={}), 422)
    ok(env.as_(ADMIN).patch(f"{B}/admin/users/555/status", json={"is_active": False}), 404)
    # admins cannot lock themselves out
    ok(env.as_(ADMIN).patch(f"{B}/admin/users/99/status", json={"is_active": False}), 409)
    ok(env.as_(ADMIN).patch(f"{B}/admin/users/99/role", json={"role": "customer"}), 409)
    assert env.as_(ADMIN).get(f"{B}/admin/users/99").json()["role"] == "admin"


# ======================= adapter flexibility (unit level) =======================
def _adapter_db(monkeypatch, users_cols, roles_table=None, rows=()):
    meta = MetaData()
    users = Table("users", meta, Column("id", Integer, primary_key=True), Column("email", String), *users_cols)
    roles = Table("roles", meta, Column("id", Integer, primary_key=True), Column("name", String)) if roles_table else None
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    meta.create_all(engine)
    with engine.begin() as c:
        if roles is not None:
            c.execute(roles.insert(), [{"id": 1, "name": "Admin"}, {"id": 2, "name": "Customer"}])
        c.execute(users.insert(), list(rows))
    monkeypatch.setattr(admin_users, "users_table", lambda: users)
    monkeypatch.setattr(admin_users, "roles_table", lambda: roles)
    return sessionmaker(bind=engine)()


def test_adapter_with_boolean_admin_flag(monkeypatch):
    db = _adapter_db(monkeypatch, [Column("is_admin", Boolean), Column("is_active", Boolean)],
                     rows=[{"id": 1, "email": "a@x.com", "is_admin": False, "is_active": True},
                           {"id": 2, "email": "b@x.com", "is_admin": True, "is_active": True}])
    items, total = admin_users.list_users(db, None, None, "admin", 1, 10)
    assert total == 1 and items[0]["email"] == "b@x.com" and items[0]["role"] == "admin"
    assert admin_users.set_role(db, 1, "admin")["role"] == "admin"
    assert admin_users.list_users(db, None, None, "customer", 1, 10)[1] == 0
    assert admin_users.set_active(db, 1, False)["is_active"] is False


def test_adapter_with_role_id_and_roles_table(monkeypatch):
    db = _adapter_db(monkeypatch, [Column("role_id", Integer)], roles_table=True,
                     rows=[{"id": 1, "email": "a@x.com", "role_id": 2}, {"id": 2, "email": "b@x.com", "role_id": 1}])
    assert admin_users.get_user(db, 1)["role"] == "customer" and admin_users.get_user(db, 2)["role"] == "admin"
    assert admin_users.list_users(db, None, None, "admin", 1, 10)[0][0]["email"] == "b@x.com"
    assert admin_users.set_role(db, 1, "admin")["role"] == "admin"


def test_adapter_reports_missing_capabilities(monkeypatch):
    db = _adapter_db(monkeypatch, [], rows=[{"id": 1, "email": "a@x.com"}])
    with pytest.raises(HTTPException) as e:
        admin_users.set_active(db, 1, False)
    assert e.value.status_code == 409 and "is_active" in e.value.detail
    with pytest.raises(HTTPException) as e:
        admin_users.set_role(db, 1, "admin")
    assert e.value.status_code == 409
    with pytest.raises(HTTPException) as e:
        admin_users.list_users(db, None, True, None, 1, 10)
    assert e.value.status_code == 409
    assert admin_users.get_user(db, 1)["role"] is None
