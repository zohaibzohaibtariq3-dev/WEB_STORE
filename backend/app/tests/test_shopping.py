"""Phase 5 tests: cart, wishlist, addresses, promo codes.

Self-contained (own FastAPI app, auth overridden). Uses TEST_DATABASE_URL (separate Postgres DB) if set,
otherwise in-memory SQLite. Phase 4 catalog routes are used to seed products.
"""
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.dependencies import get_current_user
from app.models import address, cart as cart_models, catalog, promo, shipping  # noqa: F401  (register tables)
from app.routers.catalog import router as catalog_router
from app.routers.shopping import router as shopping_router
from app.services import promo_service
from app.tests.factories import seed_postgres_api_rows

B = "/api/v1"
ADMIN = SimpleNamespace(id=99, is_admin=True)
ALICE = SimpleNamespace(id=1, is_admin=False)
BOB = SimpleNamespace(id=2, is_admin=False)

OWN_TABLES = [catalog.Category, catalog.Brand, catalog.ProductColor, catalog.ProductSize, catalog.Product,
              catalog.ProductImage, catalog.ProductVariant, promo.PromoCode, promo.PromoCodeUsage,
              cart_models.Cart, cart_models.CartItem, cart_models.Wishlist, cart_models.WishlistItem, address.Address,
              shipping.ShippingMethod]
TABLES = [m.__table__ for m in OWN_TABLES]


@pytest.fixture()
def env(monkeypatch):
    monkeypatch.setenv("DELIVERY_FEE", "15.00")
    monkeypatch.setenv("FREE_DELIVERY_THRESHOLD", "200.00")
    url = os.getenv("TEST_DATABASE_URL", "sqlite://")
    sqlite = url.startswith("sqlite")
    kwargs = {"connect_args": {"check_same_thread": False}, "poolclass": StaticPool} if sqlite else {}
    engine = create_engine(url, **kwargs)
    if sqlite:
        Base.metadata.drop_all(engine, tables=TABLES)
        Base.metadata.create_all(engine, tables=TABLES)
        with engine.begin() as c:  # minimal stand-in for the Phase 3 countries table
            c.execute(text("DROP TABLE IF EXISTS countries"))
            c.execute(text("CREATE TABLE countries (id INTEGER PRIMARY KEY, name VARCHAR)"))
            c.execute(text("INSERT INTO countries (id, name) VALUES (1, 'Pakistan'), (2, 'Kenya')"))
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
    app.include_router(catalog_router, prefix=B)
    app.include_router(shopping_router, prefix=B)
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


def seed_catalog(env):
    c = env.as_(ADMIN)
    cat = ok(c.post(f"{B}/categories", json={"name": "Tees"})).json()
    red = ok(c.post(f"{B}/products/colors", json={"name": "Red"})).json()
    blue = ok(c.post(f"{B}/products/colors", json={"name": "Blue"})).json()
    s = ok(c.post(f"{B}/products/sizes", json={"name": "S", "sort_order": 1})).json()
    l = ok(c.post(f"{B}/products/sizes", json={"name": "L", "sort_order": 3})).json()
    tee = ok(c.post(f"{B}/products", json={
        "name": "Basic Tee", "price": "50.00", "discounted_price": "40.00", "sku": "TEE-001", "category_id": cat["id"],
        "variants": [{"color_id": red["id"], "size_id": s["id"], "stock_quantity": 5},
                     {"color_id": blue["id"], "size_id": l["id"], "stock_quantity": 0}]})).json()
    cap = ok(c.post(f"{B}/products", json={"name": "Plain Cap", "price": "20.00", "sku": "CAP-001",
                                          "category_id": cat["id"], "stock_quantity": 3})).json()
    return SimpleNamespace(tee=tee, cap=cap, red=red["id"], blue=blue["id"], s=s["id"], l=l["id"])


def promo_body(**kw):
    body = {"code": "SAVE10", "discount_type": "percentage", "discount_value": "10"}
    body.update(kw)
    return body


# ======================= CART =======================
def test_cart_requires_selection_and_stock_rules(env):
    d = seed_catalog(env)
    c = env.as_(ALICE)
    assert c.get(f"{B}/cart").json()["items"] == []
    assert c.get(f"{B}/cart").json()["total"] == "0.00"
    # variants need color + size
    ok(c.post(f"{B}/cart/items", json={"product_id": d.tee["id"]}), 422)
    ok(c.post(f"{B}/cart/items", json={"product_id": d.tee["id"], "color_id": d.red, "size_id": d.l}), 404)  # no such combo
    ok(c.post(f"{B}/cart/items", json={"product_id": d.tee["id"], "color_id": d.blue, "size_id": d.l}), 400)  # out of stock
    ok(c.post(f"{B}/cart/items", json={"product_id": d.cap["id"], "color_id": d.red, "size_id": d.s}), 422)  # cap has no variants
    ok(c.post(f"{B}/cart/items", json={"product_id": 9999}), 404)
    # over-stock add
    ok(c.post(f"{B}/cart/items", json={"product_id": d.tee["id"], "quantity": 6, "color_id": d.red, "size_id": d.s}), 400)
    r = ok(c.post(f"{B}/cart/items", json={"product_id": d.tee["id"], "quantity": 3, "color_id": d.red, "size_id": d.s}), 201).json()
    # adding the same variant merges, and the merged quantity is still stock-checked
    ok(c.post(f"{B}/cart/items", json={"product_id": d.tee["id"], "quantity": 2, "color_id": d.red, "size_id": d.s}), 201)
    ok(c.post(f"{B}/cart/items", json={"product_id": d.tee["id"], "quantity": 1, "color_id": d.red, "size_id": d.s}), 400)
    cart = c.get(f"{B}/cart").json()
    assert len(cart["items"]) == 1 and cart["items"][0]["quantity"] == 5
    assert cart["items"][0]["color"] == "Red" and cart["items"][0]["size"] == "S"


def test_cart_totals_are_computed_on_server(env):
    d = seed_catalog(env)
    c = env.as_(ALICE)
    ok(c.post(f"{B}/cart/items", json={"product_id": d.tee["id"], "quantity": 2, "color_id": d.red, "size_id": d.s}))
    cart = ok(c.post(f"{B}/cart/items", json={"product_id": d.cap["id"], "quantity": 1})).json()
    # regular: 2*50 + 20 = 120 ; product discount 2*10 = 20 ; goods 100 ; delivery 15 (< 200)
    assert (cart["subtotal"], cart["product_discount"], cart["promo_discount"]) == ("120.00", "20.00", "0.00")
    assert (cart["delivery_fee"], cart["total"], cart["item_count"]) == ("15.00", "115.00", 3)
    line = next(i for i in cart["items"] if i["product_id"] == d.tee["id"])
    assert (line["unit_price"], line["original_price"], line["line_total"]) == ("40.00", "50.00", "80.00")
    # extra client-sent price fields are ignored
    r = c.post(f"{B}/cart/items", json={"product_id": d.cap["id"], "quantity": 1, "price": "0.01", "total": "0"})
    assert r.json()["total"] == "135.00"  # 2*40 + 2*20 = 120 + 15 delivery


def test_free_delivery_threshold(env, monkeypatch):
    d = seed_catalog(env)
    c = env.as_(ALICE)
    monkeypatch.setenv("FREE_DELIVERY_THRESHOLD", "100.00")
    ok(c.post(f"{B}/cart/items", json={"product_id": d.tee["id"], "quantity": 3, "color_id": d.red, "size_id": d.s}))
    cart = c.get(f"{B}/cart").json()  # goods = 120 >= 100
    assert cart["delivery_fee"] == "0.00" and cart["total"] == "120.00"


def test_cart_update_remove_clear_and_isolation(env):
    d = seed_catalog(env)
    alice = env.as_(ALICE)
    cart = ok(alice.post(f"{B}/cart/items", json={"product_id": d.cap["id"], "quantity": 1})).json()
    item_id = cart["items"][0]["id"]
    assert ok(alice.patch(f"{B}/cart/items/{item_id}", json={"quantity": 3})).json()["items"][0]["quantity"] == 3
    ok(alice.patch(f"{B}/cart/items/{item_id}", json={"quantity": 4}), 400)   # stock is 3
    ok(alice.patch(f"{B}/cart/items/{item_id}", json={"quantity": 0}), 422)
    bob = env.as_(BOB)
    ok(bob.patch(f"{B}/cart/items/{item_id}", json={"quantity": 1}), 404)    # not Bob's item
    ok(bob.delete(f"{B}/cart/items/{item_id}"), 404)
    assert bob.get(f"{B}/cart").json()["items"] == []
    alice = env.as_(ALICE)
    assert ok(alice.delete(f"{B}/cart/items/{item_id}")).json()["items"] == []
    ok(alice.post(f"{B}/cart/items", json={"product_id": d.cap["id"], "quantity": 2}))
    assert ok(alice.delete(f"{B}/cart")).json()["item_count"] == 0


def test_cart_flags_stock_changes_after_adding(env):
    d = seed_catalog(env)
    alice = env.as_(ALICE)
    ok(alice.post(f"{B}/cart/items", json={"product_id": d.cap["id"], "quantity": 3}))
    admin = env.as_(ADMIN)
    ok(admin.patch(f"{B}/products/{d.cap['id']}", json={"stock_quantity": 1}))
    cart = env.as_(ALICE).get(f"{B}/cart").json()
    assert cart["has_issues"] is True and cart["items"][0]["issue"] == "Only 1 left in stock"
    ok(env.as_(ADMIN).patch(f"{B}/products/{d.cap['id']}", json={"status": "archived"}))
    assert env.as_(ALICE).get(f"{B}/cart").json()["items"][0]["issue"] == "This product is no longer available"


# ======================= PROMO CODES =======================
def test_promo_admin_crud_and_validation(env):
    c = env.as_(ADMIN)
    p = ok(c.post(f"{B}/promo-codes", json=promo_body(code="save10")), 201).json()
    assert p["code"] == "SAVE10"
    ok(c.post(f"{B}/promo-codes", json=promo_body(code="Save10")), 409)
    ok(c.post(f"{B}/promo-codes", json=promo_body(code="BAD", discount_value="150")), 422)
    ok(c.post(f"{B}/promo-codes", json=promo_body(code="X", discount_value="5")), 422)  # code too short
    ok(c.post(f"{B}/promo-codes", json=promo_body(code="DATES", starts_at="2030-02-01T00:00:00Z",
                                                  expires_at="2030-01-01T00:00:00Z")), 422)
    assert ok(c.patch(f"{B}/promo-codes/{p['id']}", json={"is_active": False})).json()["is_active"] is False
    assert c.get(f"{B}/promo-codes", params={"q": "save"}).json()["total"] == 1
    env.as_(ALICE)
    ok(env.client.post(f"{B}/promo-codes", json=promo_body(code="HACK10")), 403)
    ok(env.client.get(f"{B}/promo-codes"), 403)
    env.as_(ADMIN)
    assert ok(env.client.delete(f"{B}/promo-codes/{p['id']}")).status_code == 204


def test_apply_percentage_promo_and_remove(env):
    d = seed_catalog(env)
    ok(env.as_(ADMIN).post(f"{B}/promo-codes", json=promo_body(code="SAVE10")), 201)
    c = env.as_(ALICE)
    ok(c.post(f"{B}/cart/promo", json={"code": "SAVE10"}), 400)  # empty cart
    ok(c.post(f"{B}/cart/items", json={"product_id": d.tee["id"], "quantity": 2, "color_id": d.red, "size_id": d.s}))
    ok(c.post(f"{B}/cart/promo", json={"code": "NOPE"}), 404)
    v = ok(c.post(f"{B}/promo-codes/validate", json={"code": "save10"})).json()
    assert v["discount_amount"] == "8.00"                       # 10% of 80.00
    cart = ok(c.post(f"{B}/cart/promo", json={"code": "save10"})).json()
    assert cart["promo"]["code"] == "SAVE10" and cart["promo_discount"] == "8.00"
    assert (cart["discount_total"], cart["total"]) == ("28.00", "87.00")  # 100 - 8 + 15... goods 72 + 15
    assert ok(c.delete(f"{B}/cart/promo")).json()["promo"] is None


def test_promo_fixed_cap_and_minimum(env):
    d = seed_catalog(env)
    a = env.as_(ADMIN)
    ok(a.post(f"{B}/promo-codes", json=promo_body(code="FLAT500", discount_type="fixed", discount_value="500")), 201)
    ok(a.post(f"{B}/promo-codes", json=promo_body(code="CAPPED", discount_value="50", max_discount_amount="5")), 201)
    ok(a.post(f"{B}/promo-codes", json=promo_body(code="BIGSPEND", min_order_amount="500")), 201)
    c = env.as_(ALICE)
    ok(c.post(f"{B}/cart/items", json={"product_id": d.cap["id"], "quantity": 2}))   # goods 40
    assert c.post(f"{B}/cart/promo", json={"code": "FLAT500"}).json()["promo_discount"] == "40.00"  # never > goods
    assert c.post(f"{B}/cart/promo", json={"code": "CAPPED"}).json()["promo_discount"] == "5.00"
    r = ok(c.post(f"{B}/cart/promo", json={"code": "BIGSPEND"}), 400)
    assert "minimum order" in r.json()["detail"].lower()


def test_promo_expired_inactive_not_started_and_limits(env):
    d = seed_catalog(env)
    a = env.as_(ADMIN)
    now = datetime.now(timezone.utc)
    ok(a.post(f"{B}/promo-codes", json=promo_body(code="OLD10", expires_at=(now - timedelta(days=1)).isoformat())), 201)
    ok(a.post(f"{B}/promo-codes", json=promo_body(code="SOON10", starts_at=(now + timedelta(days=1)).isoformat())), 201)
    ok(a.post(f"{B}/promo-codes", json=promo_body(code="OFF10", is_active=False)), 201)
    lim = ok(a.post(f"{B}/promo-codes", json=promo_body(code="ONCE10", per_user_limit=1, usage_limit=2)), 201).json()
    c = env.as_(ALICE)
    ok(c.post(f"{B}/cart/items", json={"product_id": d.cap["id"], "quantity": 1}))
    for code, word in [("OLD10", "expired"), ("SOON10", "not valid yet"), ("OFF10", "not active")]:
        assert word in ok(c.post(f"{B}/cart/promo", json={"code": code}), 400).json()["detail"].lower()
    # usage tracking: per-user + global limits
    Session = env.Sess
    with Session() as db:
        pc = promo_service.get_by_code(db, "ONCE10")
        promo_service.record_usage(db, pc, ALICE.id, None, Decimal("2.00"))
        db.commit()
    assert "already used" in ok(c.post(f"{B}/cart/promo", json={"code": "ONCE10"}), 400).json()["detail"].lower()
    bob = env.as_(BOB)
    ok(bob.post(f"{B}/cart/items", json={"product_id": d.cap["id"], "quantity": 1}))
    ok(bob.post(f"{B}/cart/promo", json={"code": "ONCE10"}))
    with Session() as db:
        pc = promo_service.get_by_code(db, "ONCE10")
        promo_service.record_usage(db, pc, BOB.id, None, Decimal("2.00"))
        db.commit()
        with pytest.raises(Exception):  # usage_limit=2 reached -> atomic guard rejects a 3rd use
            promo_service.record_usage(db, pc, 3, None, Decimal("2.00"))
    assert "usage limit" in ok(bob.post(f"{B}/cart/promo", json={"code": "ONCE10"}), 400).json()["detail"].lower()
    # a used code cannot be deleted, only deactivated
    ok(env.as_(ADMIN).delete(f"{B}/promo-codes/{lim['id']}"), 409)


def test_applied_promo_goes_invalid_when_cart_shrinks(env):
    d = seed_catalog(env)
    ok(env.as_(ADMIN).post(f"{B}/promo-codes", json=promo_body(code="MIN60", min_order_amount="60")), 201)
    c = env.as_(ALICE)
    ok(c.post(f"{B}/cart/items", json={"product_id": d.tee["id"], "quantity": 2, "color_id": d.red, "size_id": d.s}))
    cart = ok(c.post(f"{B}/cart/promo", json={"code": "MIN60"})).json()
    item_id = cart["items"][0]["id"]
    cart = ok(c.patch(f"{B}/cart/items/{item_id}", json={"quantity": 1})).json()  # goods 40 < 60
    assert cart["promo"]["valid"] is False and cart["promo_discount"] == "0.00" and "minimum" in cart["promo"]["message"].lower()


# ======================= WISHLIST =======================
def test_wishlist_flow(env):
    d = seed_catalog(env)
    c = env.as_(ALICE)
    empty = c.get(f"{B}/wishlist").json()
    assert empty == {"items": [], "count": 0, "message": "Your wishlist is empty"}
    assert c.get(f"{B}/wishlist/check/{d.cap['id']}").json()["in_wishlist"] is False
    ok(c.post(f"{B}/wishlist/items", json={"product_id": 9999}), 404)
    ok(c.post(f"{B}/wishlist/items", json={"product_id": d.cap["id"]}), 201)
    wl = ok(c.post(f"{B}/wishlist/items", json={"product_id": d.cap["id"]}), 201).json()  # idempotent
    assert wl["count"] == 1 and wl["items"][0]["product"]["slug"] == "plain-cap"
    ok(c.post(f"{B}/wishlist/items", json={"product_id": d.tee["id"]}))
    assert c.get(f"{B}/wishlist/check/{d.cap['id']}").json()["in_wishlist"] is True
    assert env.as_(BOB).get(f"{B}/wishlist").json()["count"] == 0   # per-user
    c = env.as_(ALICE)
    # move to cart: variant products need color+size, and a failed move keeps the wishlist item
    ok(c.post(f"{B}/wishlist/items/{d.tee['id']}/move-to-cart", json={}), 422)
    assert c.get(f"{B}/wishlist").json()["count"] == 2
    cart = ok(c.post(f"{B}/wishlist/items/{d.tee['id']}/move-to-cart",
                     json={"color_id": d.red, "size_id": d.s, "quantity": 2})).json()
    assert cart["item_count"] == 2 and c.get(f"{B}/wishlist").json()["count"] == 1
    ok(c.post(f"{B}/wishlist/items/{d.cap['id']}/move-to-cart"))          # body optional
    assert c.get(f"{B}/wishlist").json()["count"] == 0
    ok(c.post(f"{B}/wishlist/items/{d.cap['id']}/move-to-cart"), 404)
    ok(c.post(f"{B}/wishlist/items", json={"product_id": d.cap["id"]}))
    assert ok(c.delete(f"{B}/wishlist/items/{d.cap['id']}")).json()["count"] == 0
    ok(c.delete(f"{B}/wishlist/items/{d.cap['id']}"), 404)
    ok(c.post(f"{B}/wishlist/items", json={"product_id": d.cap["id"]}))
    assert ok(c.delete(f"{B}/wishlist")).json()["count"] == 0


# ======================= ADDRESSES =======================
ADDR = {"first_name": "Zohaib", "last_name": "Tariq", "street_address": "House 12, Street 4", "city": "Islamabad",
        "country_id": 1, "postal_code": "44000", "phone": "+92 300 1234567"}


def test_address_crud_default_rules_and_validation(env):
    c = env.as_(ALICE)
    a1 = ok(c.post(f"{B}/addresses", json=ADDR), 201).json()
    assert a1["is_default"] is True                                   # first address becomes default
    a2 = ok(c.post(f"{B}/addresses", json={**ADDR, "city": "Lahore", "is_default": True}), 201).json()
    lst = c.get(f"{B}/addresses").json()
    assert [a["id"] for a in lst] == [a2["id"], a1["id"]] and [a["is_default"] for a in lst] == [True, False]
    a3 = ok(c.post(f"{B}/addresses", json={**ADDR, "city": "Karachi"}), 201).json()
    assert a3["is_default"] is False
    assert ok(c.post(f"{B}/addresses/{a1['id']}/default")).json()["is_default"] is True
    assert sum(a["is_default"] for a in c.get(f"{B}/addresses").json()) == 1
    upd = ok(c.patch(f"{B}/addresses/{a3['id']}", json={"city": "Quetta", "apartment": "Floor 2"})).json()
    assert upd["city"] == "Quetta" and upd["apartment"] == "Floor 2" and upd["first_name"] == "Zohaib"
    ok(c.patch(f"{B}/addresses/{a1['id']}", json={"is_default": False}), 400)
    # validation
    ok(c.post(f"{B}/addresses", json={**ADDR, "phone": "abc"}), 422)
    ok(c.post(f"{B}/addresses", json={**ADDR, "country_id": 777}), 422)
    ok(c.post(f"{B}/addresses", json={k: v for k, v in ADDR.items() if k != "city"}), 422)
    ok(c.patch(f"{B}/addresses/{a3['id']}", json={"country_id": 777}), 422)
    # delete default promotes another
    assert ok(c.delete(f"{B}/addresses/{a1['id']}")).status_code == 204
    left = c.get(f"{B}/addresses").json()
    assert len(left) == 2 and sum(a["is_default"] for a in left) == 1


def test_addresses_are_private_and_limited(env):
    alice = env.as_(ALICE)
    a = ok(alice.post(f"{B}/addresses", json=ADDR), 201).json()
    bob = env.as_(BOB)
    assert bob.get(f"{B}/addresses").json() == []
    ok(bob.get(f"{B}/addresses/{a['id']}"), 404)
    ok(bob.patch(f"{B}/addresses/{a['id']}", json={"city": "Hacked"}), 404)
    ok(bob.post(f"{B}/addresses/{a['id']}/default"), 404)
    ok(bob.delete(f"{B}/addresses/{a['id']}"), 404)
    for _ in range(9):
        ok(env.as_(ALICE).post(f"{B}/addresses", json=ADDR), 201)
    ok(env.as_(ALICE).post(f"{B}/addresses", json=ADDR), 400)  # max 10
