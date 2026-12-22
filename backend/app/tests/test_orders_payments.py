"""Phase 6 tests: checkout, orders, payments (COD / bank / online webhook), refunds.

Self-contained (own FastAPI app, auth overridden). Uses TEST_DATABASE_URL (separate Postgres DB) if set,
otherwise in-memory SQLite. Phases 4-5 routers are used to seed catalog, carts, addresses and promos.
"""
import hashlib
import hmac
import json
import os
import time
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.dependencies import get_current_user
from app.models import (address, cart as cart_models, catalog, order as order_models, payment as payment_models, promo,
                        shipping)
from app.routers.catalog import router as catalog_router
from app.routers.commerce import router as commerce_router
from app.routers.shopping import router as shopping_router
from app.services import events
from app.tests.factories import seed_postgres_api_rows

B = "/api/v1"
SECRET = "whsec_test_secret"
ADMIN = SimpleNamespace(id=99, is_admin=True)
ALICE = SimpleNamespace(id=1, is_admin=False)
BOB = SimpleNamespace(id=2, is_admin=False)
ADDR = {"first_name": "Zohaib", "last_name": "Tariq", "street_address": "House 12, Street 4", "city": "Islamabad",
        "country_id": 1, "postal_code": "44000", "phone": "+92 300 1234567"}

TABLES = [m.__table__ for m in [
    catalog.Category, catalog.Brand, catalog.ProductColor, catalog.ProductSize, catalog.Product, catalog.ProductImage,
    catalog.ProductVariant, promo.PromoCode, promo.PromoCodeUsage, cart_models.Cart, cart_models.CartItem,
    cart_models.Wishlist, cart_models.WishlistItem, address.Address, order_models.Order, order_models.OrderItem,
    order_models.OrderStatusHistory, payment_models.PaymentMethod, payment_models.Payment,
    payment_models.PaymentWebhookEvent, payment_models.Refund, shipping.ShippingMethod, shipping.Shipment,
    shipping.ShipmentTracking]]


@pytest.fixture()
def env(monkeypatch):
    for k, v in {"DELIVERY_FEE": "15.00", "FREE_DELIVERY_THRESHOLD": "200.00", "CURRENCY": "USD",
                 "PAYMENT_PROVIDER_SECRET": SECRET, "PAYMENT_PROVIDER": "generic_hmac"}.items():
        monkeypatch.setenv(k, v)
    events.clear_subscribers()
    url = os.getenv("TEST_DATABASE_URL", "sqlite://")
    sqlite = url.startswith("sqlite")
    kwargs = {"connect_args": {"check_same_thread": False}, "poolclass": StaticPool} if sqlite else {}
    engine = create_engine(url, **kwargs)
    if sqlite:
        Base.metadata.drop_all(engine, tables=TABLES)
        Base.metadata.create_all(engine, tables=TABLES)
        with engine.begin() as c:
            c.execute(text("DROP TABLE IF EXISTS countries"))
            c.execute(text("CREATE TABLE countries (id INTEGER PRIMARY KEY, name VARCHAR)"))
            c.execute(text("INSERT INTO countries (id, name) VALUES (1, 'Pakistan')"))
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
    for r in (catalog_router, shopping_router, commerce_router):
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
        "name": "Basic Tee", "price": "50.00", "discounted_price": "40.00", "sku": "TEE-001", "category_id": cat["id"],
        "variants": [{"color_id": red["id"], "size_id": s["id"], "stock_quantity": 5}]})).json()
    cap = ok(c.post(f"{B}/products", json={"name": "Plain Cap", "price": "20.00", "sku": "CAP-001",
                                          "category_id": cat["id"], "stock_quantity": 3})).json()
    return SimpleNamespace(tee=tee, cap=cap, red=red["id"], s=s["id"])


def stock(env, d):
    with env.Sess() as db:
        v = db.scalar(select(catalog.ProductVariant.stock_quantity))
        t = db.get(catalog.Product, d.tee["id"]).stock_quantity
        cap = db.get(catalog.Product, d.cap["id"]).stock_quantity
    return v, t, cap


def fill_cart(env, d, user=ALICE, tee=2, cap=1):
    c = env.as_(user)
    if tee:
        ok(c.post(f"{B}/cart/items", json={"product_id": d.tee["id"], "quantity": tee, "color_id": d.red, "size_id": d.s}))
    if cap:
        ok(c.post(f"{B}/cart/items", json={"product_id": d.cap["id"], "quantity": cap}))
    return c


def add_address(env, user=ALICE):
    return ok(env.as_(user).post(f"{B}/addresses", json=ADDR), 201).json()


def place(env, user=ALICE, method="cod", key=None, **extra):
    headers = {"Idempotency-Key": key} if key else {}
    return env.as_(user).post(f"{B}/checkout/place-order", json={"payment_method": method, **extra}, headers=headers)


def signed(event_id, etype, reference, amount, currency="USD", secret=SECRET, ts=None, **data):
    body = json.dumps({"event_id": event_id, "type": etype,
                       "data": {"reference": reference, "amount": str(amount), "currency": currency, **data}}).encode()
    ts = int(ts if ts is not None else time.time())
    sig = hmac.new(secret.encode(), str(ts).encode() + b"." + body, hashlib.sha256).hexdigest()
    return body, {"X-Signature": f"t={ts},v1={sig}", "Content-Type": "application/json"}


def post_webhook(env, *args, **kw):
    body, headers = signed(*args, **kw)
    return env.client.post(f"{B}/payments/webhook/generic_hmac", content=body, headers=headers)


# ======================= CHECKOUT =======================
def test_checkout_summary_reports_issues_then_ready(env):
    d = seed(env)
    c = env.as_(ALICE)
    s = c.get(f"{B}/checkout/summary").json()
    assert s["ready"] is False and "Your cart is empty" in s["issues"]
    fill_cart(env, d)
    s = c.get(f"{B}/checkout/summary").json()
    assert s["ready"] is False and any("address" in i for i in s["issues"])
    add_address(env)
    s = env.as_(ALICE).get(f"{B}/checkout/summary").json()
    assert s["ready"] is True and s["issues"] == [] and s["address"]["is_default"] is True
    assert s["cart"]["total"] == "115.00"
    assert {m["code"] for m in s["payment_methods"]} == {"cod", "bank_transfer", "online"}


def test_place_cod_order_end_to_end(env):
    d = seed(env)
    fill_cart(env, d)
    addr = add_address(env)
    published = []
    events.subscribe("order.placed", lambda **kw: published.append(kw))
    r = place(env, address_id=addr["id"], notes="Leave at gate")
    assert r.status_code == 201, r.text
    o = r.json()
    assert o["order_number"].startswith("AFR-") and o["status"] == "pending" and o["payment_status"] == "pending"
    assert (o["subtotal"], o["product_discount"], o["delivery_fee"], o["total"]) == ("120.00", "20.00", "15.00", "115.00")
    assert o["item_count"] == 3 and len(o["items"]) == 2 and o["can_cancel"] is True
    tee = next(i for i in o["items"] if i["product_name"] == "Basic Tee")
    assert (tee["color"], tee["size"], tee["unit_price"], tee["line_total"], tee["sku"]) == ("Red", "S", "40.00", "80.00", "TEE-001")
    assert o["payment"]["method_code"] == "cod" and o["payment"]["status"] == "pending" and o["payment"]["amount"] == "115.00"
    assert [h["to_status"] for h in o["status_history"]] == ["pending"]
    assert o["shipping_address"]["city"] == "Islamabad" and o["shipping_address"]["country_name"] == "Pakistan"
    # stock reduced (variant + product), cart emptied, event published
    assert stock(env, d) == (3, 3, 2)
    assert env.as_(ALICE).get(f"{B}/cart").json()["items"] == []
    assert published and published[0]["order_id"] == o["id"]
    # snapshot survives address edits
    env.as_(ALICE).patch(f"{B}/addresses/{addr['id']}", json={"city": "Lahore"})
    assert env.as_(ALICE).get(f"{B}/orders/{o['id']}").json()["shipping_address"]["city"] == "Islamabad"
    # lookup by number and history list
    assert env.as_(ALICE).get(f"{B}/orders/number/{o['order_number'].lower()}").json()["id"] == o["id"]
    hist = env.as_(ALICE).get(f"{B}/orders").json()
    assert hist["total"] == 1 and hist["items"][0]["item_count"] == 3


def test_default_address_used_when_omitted_and_validation(env):
    d = seed(env)
    fill_cart(env, d, cap=0)
    ok(place(env), 400)                                         # no address yet
    add_address(env)
    ok(place(env, method="cheque"), 422)
    ok(place(env, address_id=9999), 404)
    bobs = add_address(env, BOB)
    ok(place(env, address_id=bobs["id"]), 404)                  # someone else's address
    ok(place(env, user=ALICE), 201)
    ok(place(env), 400)                                         # cart now empty


def test_idempotency_key_prevents_duplicate_orders(env):
    d = seed(env)
    fill_cart(env, d)
    add_address(env)
    first = place(env, key="checkout-attempt-0001")
    assert first.status_code == 201
    again = place(env, key="checkout-attempt-0001")
    assert again.status_code == 200 and again.json()["id"] == first.json()["id"]
    assert env.as_(ALICE).get(f"{B}/orders").json()["total"] == 1
    assert stock(env, d) == (3, 3, 2)                           # decremented once only
    ok(place(env, key="short"), 422)


def test_stock_problems_block_checkout_and_change_nothing(env):
    d = seed(env)
    fill_cart(env, d, tee=3, cap=2)
    add_address(env)
    ok(env.as_(ADMIN).patch(f"{B}/products/{d.cap['id']}", json={"stock_quantity": 1}))
    r = place(env)
    assert r.status_code == 409 and any("only 1 left" in i for i in r.json()["detail"]["issues"])
    assert stock(env, d) == (5, 5, 1)
    assert env.as_(ALICE).get(f"{B}/cart").json()["item_count"] == 5     # cart untouched
    ok(env.as_(ADMIN).patch(f"{B}/products/{d.cap['id']}", json={"status": "archived"}))
    assert any("no longer available" in i for i in place(env).json()["detail"]["issues"])


def test_last_item_cannot_be_bought_twice(env):
    d = seed(env)
    ok(env.as_(ADMIN).patch(f"{B}/products/{d.cap['id']}", json={"stock_quantity": 1}))
    for u in (ALICE, BOB):
        fill_cart(env, d, user=u, tee=0, cap=1)
        add_address(env, u)
    ok(place(env, user=ALICE), 201)
    r = place(env, user=BOB)
    assert r.status_code == 409
    assert stock(env, d)[2] == 0                                # never negative


def test_prices_come_from_server_not_client(env):
    d = seed(env)
    fill_cart(env, d, tee=0, cap=1)
    add_address(env)
    r = env.as_(ALICE).post(f"{B}/checkout/place-order", json={"payment_method": "cod", "total": "0.01", "subtotal": "0"})
    assert r.status_code == 201 and r.json()["total"] == "35.00"           # 20 + 15 delivery


# ======================= PROMO AT CHECKOUT =======================
def test_promo_usage_recorded_and_released_on_cancel(env):
    d = seed(env)
    ok(env.as_(ADMIN).post(f"{B}/promo-codes", json={"code": "SAVE10", "discount_type": "percentage",
                                                     "discount_value": "10", "per_user_limit": 1}), 201)
    c = fill_cart(env, d)
    add_address(env)
    ok(c.post(f"{B}/cart/promo", json={"code": "SAVE10"}))
    o = ok(place(env), 201).json()
    assert o["promo_code"] == "SAVE10" and o["promo_discount"] == "10.00" and o["total"] == "105.00"  # 100 goods - 10% + 15 delivery
    promos = env.as_(ADMIN).get(f"{B}/promo-codes").json()["items"]
    assert promos[0]["used_count"] == 1
    # cart's promo detached; per-user limit now blocks reuse
    fill_cart(env, d, tee=0, cap=1)
    ok(env.as_(ALICE).post(f"{B}/cart/promo", json={"code": "SAVE10"}), 400)
    # cancelling gives the usage back
    ok(env.as_(ALICE).post(f"{B}/orders/{o['id']}/cancel", json={"reason": "changed mind"}))
    assert env.as_(ADMIN).get(f"{B}/promo-codes").json()["items"][0]["used_count"] == 0
    ok(env.as_(ALICE).post(f"{B}/cart/promo", json={"code": "SAVE10"}))


def test_promo_that_became_invalid_blocks_order(env):
    d = seed(env)
    p = ok(env.as_(ADMIN).post(f"{B}/promo-codes", json={"code": "FLASH5", "discount_type": "fixed",
                                                         "discount_value": "5"}), 201).json()
    c = fill_cart(env, d, tee=0, cap=1)
    add_address(env)
    ok(c.post(f"{B}/cart/promo", json={"code": "FLASH5"}))
    ok(env.as_(ADMIN).patch(f"{B}/promo-codes/{p['id']}", json={"is_active": False}))
    r = place(env)
    assert r.status_code == 400 and "not active" in r.json()["detail"]
    assert stock(env, d)[2] == 3


# ======================= CANCEL / STATUS =======================
def test_cancel_restores_stock_and_cancels_payment(env):
    d = seed(env)
    fill_cart(env, d)
    add_address(env)
    o = ok(place(env), 201).json()
    assert stock(env, d) == (3, 3, 2)
    c = env.as_(BOB)
    ok(c.post(f"{B}/orders/{o['id']}/cancel"), 404)              # not Bob's order
    ok(c.get(f"{B}/orders/{o['id']}"), 404)
    done = ok(env.as_(ALICE).post(f"{B}/orders/{o['id']}/cancel", json={"reason": "Ordered by mistake"})).json()
    assert done["status"] == "cancelled" and done["payment_status"] == "cancelled" and done["can_cancel"] is False
    assert done["payment"]["status"] == "cancelled" and done["cancel_reason"] == "Ordered by mistake"
    assert [h["to_status"] for h in done["status_history"]] == ["pending", "cancelled"]
    assert stock(env, d) == (5, 5, 3)
    ok(env.as_(ALICE).post(f"{B}/orders/{o['id']}/cancel"), 409)  # already cancelled -> no double restore
    assert stock(env, d) == (5, 5, 3)


def test_admin_status_flow_delivery_marks_cod_paid_and_counts_sales(env):
    d = seed(env)
    fill_cart(env, d)
    add_address(env)
    o = ok(place(env), 201).json()
    ok(env.as_(ALICE).patch(f"{B}/orders/{o['id']}/status", json={"status": "confirmed"}), 403)
    a = env.as_(ADMIN)
    ok(a.patch(f"{B}/orders/{o['id']}/status", json={"status": "delivered"}), 409)       # can't skip steps
    for s in ("confirmed", "processing", "shipped"):
        ok(a.patch(f"{B}/orders/{o['id']}/status", json={"status": s, "note": f"to {s}"}))
    # shipped orders can't be cancelled by the customer
    ok(env.as_(ALICE).post(f"{B}/orders/{o['id']}/cancel"), 409)
    done = ok(env.as_(ADMIN).patch(f"{B}/orders/{o['id']}/status", json={"status": "delivered"})).json()
    assert done["status"] == "delivered" and done["payment_status"] == "paid" and done["payment"]["status"] == "paid"
    assert [h["to_status"] for h in done["status_history"]] == ["pending", "confirmed", "processing", "shipped", "delivered"]
    with env.Sess() as db:
        assert db.get(catalog.Product, d.tee["id"]).sold_count == 2 and db.get(catalog.Product, d.cap["id"]).sold_count == 1
    track = env.as_(ALICE).get(f"{B}/orders/{o['id']}/tracking").json()
    assert track["status"] == "delivered" and len(track["history"]) == 5
    ok(env.as_(ADMIN).patch(f"{B}/orders/{o['id']}/status", json={"status": "returned"}))
    ok(env.as_(ADMIN).patch(f"{B}/orders/{o['id']}/status", json={"status": "bogus"}), 422)
    assert env.as_(ADMIN).get(f"{B}/orders/admin/list", params={"status": "returned"}).json()["total"] == 1


def test_order_lists_are_scoped_and_filterable(env):
    d = seed(env)
    for u in (ALICE, BOB):
        add_address(env, u)
        fill_cart(env, d, user=u, tee=0, cap=1)
        ok(place(env, user=u), 201)
    fill_cart(env, d, user=ALICE, tee=0, cap=1)
    ok(place(env, user=ALICE), 201)
    assert env.as_(ALICE).get(f"{B}/orders").json()["total"] == 2
    assert env.as_(BOB).get(f"{B}/orders").json()["total"] == 1
    assert env.as_(ALICE).get(f"{B}/orders", params={"status": "delivered"}).json()["total"] == 0
    assert env.as_(ALICE).get(f"{B}/orders", params={"page": 2, "page_size": 1}).json()["items"][0]["id"] == 1
    ok(env.as_(ALICE).get(f"{B}/orders/admin/list"), 403)
    assert env.as_(ADMIN).get(f"{B}/orders/admin/list").json()["total"] == 3
    num = env.as_(ADMIN).get(f"{B}/orders/admin/list").json()["items"][0]["order_number"]
    assert env.as_(ADMIN).get(f"{B}/orders/admin/list", params={"q": num[-6:]}).json()["total"] == 1


def test_reorder_adds_available_items_and_reports_skipped(env):
    d = seed(env)
    fill_cart(env, d)
    add_address(env)
    o = ok(place(env), 201).json()
    ok(env.as_(ADMIN).patch(f"{B}/products/{d.cap['id']}", json={"stock_quantity": 0}))
    r = ok(env.as_(ALICE).post(f"{B}/orders/{o['id']}/reorder")).json()
    assert r["added"] == 1 and r["cart"]["item_count"] == 2
    assert r["skipped"][0]["product_name"] == "Plain Cap" and "out of stock" in r["skipped"][0]["reason"].lower()
    ok(env.as_(BOB).post(f"{B}/orders/{o['id']}/reorder"), 404)


# ======================= PAYMENTS =======================
def test_payment_methods_admin_edit_and_online_hidden_without_secret(env, monkeypatch):
    ok(env.as_(ALICE).get(f"{B}/payments/methods"))
    ok(env.as_(ALICE).patch(f"{B}/payments/methods/bank_transfer", json={"instructions": "x"}), 403)
    upd = ok(env.as_(ADMIN).patch(f"{B}/payments/methods/bank_transfer", json={"instructions": "IBAN PK00 TEST 0000"})).json()
    assert upd["instructions"] == "IBAN PK00 TEST 0000"
    assert {m["code"] for m in env.as_(ALICE).get(f"{B}/payments/methods").json()} == {"cod", "bank_transfer", "online"}
    monkeypatch.delenv("PAYMENT_PROVIDER_SECRET")
    assert {m["code"] for m in env.as_(ALICE).get(f"{B}/payments/methods").json()} == {"cod", "bank_transfer"}
    d = seed(env)
    fill_cart(env, d, cap=0)
    add_address(env)
    assert "not available" in place(env, method="online").json()["detail"]
    ok(env.as_(ADMIN).patch(f"{B}/payments/methods/cod", json={"is_active": False}))
    ok(place(env, method="cod"), 400)


def test_online_payment_webhook_flow(env):
    d = seed(env)
    fill_cart(env, d)
    add_address(env)
    o = ok(place(env, method="online"), 201).json()
    pay = o["payment"]
    assert pay["method_code"] == "online" and pay["status"] == "pending" and pay["checkout_url"].endswith(pay["reference"])
    assert pay["provider_reference"].startswith("sess_")
    # nothing the browser says can mark it paid; webhook must be signed
    assert env.client.post(f"{B}/payments/webhook/generic_hmac", json={"event_id": "e0"}).status_code == 400
    body, h = signed("evt_1", "payment.succeeded", pay["reference"], "115.00", secret="wrong-secret")
    assert env.client.post(f"{B}/payments/webhook/generic_hmac", content=body, headers=h).status_code == 400
    body, h = signed("evt_1", "payment.succeeded", pay["reference"], "115.00", ts=int(time.time()) - 3600)
    assert env.client.post(f"{B}/payments/webhook/generic_hmac", content=body, headers=h).status_code == 400   # stale
    body, h = signed("evt_1", "payment.succeeded", pay["reference"], "115.00")
    assert env.client.post(f"{B}/payments/webhook/nope", content=body, headers=h).status_code == 404
    assert env.as_(ALICE).get(f"{B}/orders/{o['id']}").json()["payment_status"] == "pending"
    # tampered amount is ignored (not marked paid)
    assert post_webhook(env, "evt_bad", "payment.succeeded", pay["reference"], "1.00").json()["status"].startswith("ignored")
    assert env.as_(ALICE).get(f"{B}/orders/{o['id']}").json()["payment_status"] == "pending"
    published = []
    events.subscribe("payment.paid", lambda **kw: published.append(kw))
    r = post_webhook(env, "evt_1", "payment.succeeded", pay["reference"], "115.00", provider_reference="gw_999")
    assert r.status_code == 200 and r.json()["status"] == "paid"
    done = env.as_(ALICE).get(f"{B}/orders/{o['id']}").json()
    assert done["payment_status"] == "paid" and done["status"] == "confirmed" and done["payment"]["provider_reference"] == "gw_999"
    assert [h["to_status"] for h in done["status_history"]] == ["pending", "confirmed"] and len(published) == 1
    # redelivery is idempotent
    assert post_webhook(env, "evt_1", "payment.succeeded", pay["reference"], "115.00").json()["status"] == "duplicate"
    assert post_webhook(env, "evt_2", "payment.succeeded", pay["reference"], "115.00").json()["status"] == "paid"
    assert len(published) == 1
    assert post_webhook(env, "evt_3", "payment.succeeded", "PAY-UNKNOWN", "1").json()["status"] == "ignored"
    hist = env.as_(ALICE).get(f"{B}/payments").json()
    assert hist["total"] == 1 and hist["items"][0]["status"] == "paid"


def test_online_failure_then_retry_then_success(env):
    d = seed(env)
    fill_cart(env, d, cap=0)
    add_address(env)
    o = ok(place(env, method="online"), 201).json()
    ref1 = o["payment"]["reference"]
    assert post_webhook(env, "f1", "payment.failed", ref1, "80.00", failure_reason="card_declined").json()["status"] == "failed"
    cur = env.as_(ALICE).get(f"{B}/orders/{o['id']}").json()
    assert cur["payment_status"] == "failed" and cur["status"] == "pending" and cur["payment"]["failure_reason"] == "card_declined"
    ok(env.as_(BOB).post(f"{B}/payments/orders/{o['id']}/retry"), 404)
    pay2 = ok(env.as_(ALICE).post(f"{B}/payments/orders/{o['id']}/retry")).json()
    assert pay2["reference"] != ref1 and pay2["status"] == "pending"
    ok(env.as_(ALICE).post(f"{B}/payments/orders/{o['id']}/retry"), 409)       # one open attempt at a time
    assert post_webhook(env, "s1", "payment.succeeded", pay2["reference"], pay2["amount"]).json()["status"] == "paid"
    cur = env.as_(ALICE).get(f"{B}/orders/{o['id']}").json()
    assert cur["status"] == "confirmed" and len(env.as_(ALICE).get(f"{B}/payments").json()["items"]) == 2
    ok(env.as_(ALICE).post(f"{B}/payments/orders/{o['id']}/retry"), 409)       # already paid


def test_webhook_without_configured_secret_is_rejected(env, monkeypatch):
    monkeypatch.delenv("PAYMENT_PROVIDER_SECRET")
    body, h = signed("x1", "payment.succeeded", "PAY-X", "1", secret="anything")
    assert env.client.post(f"{B}/payments/webhook/generic_hmac", content=body, headers=h).status_code == 503


def test_bank_transfer_flow(env):
    d = seed(env)
    fill_cart(env, d, cap=0)
    add_address(env)
    o = ok(place(env, method="bank_transfer"), 201).json()
    pid = o["payment"]["id"]
    ok(env.as_(BOB).post(f"{B}/payments/{pid}/bank-reference", json={"transfer_reference": "TRX123456"}), 404)
    ok(env.as_(ALICE).post(f"{B}/payments/{pid}/bank-reference", json={"transfer_reference": "x"}), 422)
    ref = ok(env.as_(ALICE).post(f"{B}/payments/{pid}/bank-reference", json={"transfer_reference": "TRX123456"})).json()
    assert ref["status"] == "awaiting_confirmation" and ref["provider_reference"] == "TRX123456"
    assert env.as_(ALICE).get(f"{B}/orders/{o['id']}").json()["payment_status"] == "awaiting_confirmation"
    ok(env.as_(ALICE).post(f"{B}/payments/{pid}/confirm"), 403)
    ok(env.as_(ADMIN).post(f"{B}/payments/{pid}/reject", json={"reason": "Transfer not found"}))
    assert env.as_(ALICE).get(f"{B}/orders/{o['id']}").json()["payment_status"] == "failed"
    ok(env.as_(ALICE).post(f"{B}/payments/{pid}/bank-reference", json={"transfer_reference": "TRX777777"}))  # re-submit
    done = ok(env.as_(ADMIN).post(f"{B}/payments/{pid}/confirm")).json()
    assert done["status"] == "paid" and done["paid_at"]
    order = env.as_(ALICE).get(f"{B}/orders/{o['id']}").json()
    assert order["payment_status"] == "paid" and order["status"] == "confirmed"
    ok(env.as_(ADMIN).post(f"{B}/payments/{pid}/confirm"), 409)
    assert env.as_(ADMIN).get(f"{B}/payments/admin/list", params={"status": "paid"}).json()["total"] == 1


def test_online_payment_cannot_be_confirmed_manually(env):
    d = seed(env)
    fill_cart(env, d, cap=0)
    add_address(env)
    o = ok(place(env, method="online"), 201).json()
    ok(env.as_(ADMIN).post(f"{B}/payments/{o['payment']['id']}/confirm"), 400)


def test_refunds(env):
    d = seed(env)
    fill_cart(env, d, cap=0)
    add_address(env)
    o = ok(place(env, method="bank_transfer"), 201).json()      # total 95.00
    pid = o["payment"]["id"]
    ok(env.as_(ADMIN).post(f"{B}/payments/{pid}/refunds", json={"amount": "10"}), 409)   # unpaid
    ok(env.as_(ALICE).post(f"{B}/payments/{pid}/bank-reference", json={"transfer_reference": "TRX123456"}))
    ok(env.as_(ADMIN).post(f"{B}/payments/{pid}/confirm"))
    ok(env.as_(ALICE).post(f"{B}/payments/{pid}/refunds", json={"amount": "10"}), 403)
    ok(env.as_(ADMIN).post(f"{B}/payments/{pid}/refunds", json={"amount": "500"}), 400)
    r1 = ok(env.as_(ADMIN).post(f"{B}/payments/{pid}/refunds", json={"amount": "30.00", "reason": "Damaged"}), 201).json()
    assert r1["status"] == "pending"
    ok(env.as_(ADMIN).post(f"{B}/payments/refunds/{r1['id']}/complete", json={"provider_reference": "BANK-REF-1"}))
    assert env.as_(ADMIN).get(f"{B}/payments/{pid}").status_code == 404           # admin has no ownership route
    assert env.as_(ALICE).get(f"{B}/payments/{pid}").json()["status"] == "partially_refunded"
    ok(env.as_(ADMIN).post(f"{B}/payments/refunds/{r1['id']}/complete", json={}), 409)
    ok(env.as_(ADMIN).post(f"{B}/payments/{pid}/refunds", json={"amount": "65.01"}), 400)   # only 65.00 left
    r2 = ok(env.as_(ADMIN).post(f"{B}/payments/{pid}/refunds", json={"amount": "65.00"}), 201).json()
    ok(env.as_(ADMIN).post(f"{B}/payments/refunds/{r2['id']}/complete", json={}))
    assert env.as_(ALICE).get(f"{B}/orders/{o['id']}").json()["payment_status"] == "refunded"
    assert len(env.as_(ADMIN).get(f"{B}/payments/{pid}/refunds").json()) == 2
