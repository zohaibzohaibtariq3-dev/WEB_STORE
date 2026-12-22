"""Phase 8 tests: reviews, notifications, newsletter, website content, homepage.

Self-contained (own FastAPI app, auth overridden). Uses TEST_DATABASE_URL (separate Postgres DB) if set,
otherwise in-memory SQLite. Phases 4-7 routers are used to seed catalog, orders and deliveries.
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
from app.models import (address, cart as cart_models, catalog, content, engagement, order as order_models,
                        payment as payment_models, promo, returns as return_models, shipping)
from app.routers.catalog import router as catalog_router
from app.routers.commerce import router as commerce_router
from app.routers.logistics import router as logistics_router
from app.routers.shopping import router as shopping_router
from app.routers.site import router as site_router
from app.services import events, notification_service
from app.tests.factories import seed_postgres_api_rows
from app.utils.error_handlers import register_exception_handlers

B = "/api/v1"
ADMIN = SimpleNamespace(id=99, is_admin=True, email="admin@example.com")
ALICE = SimpleNamespace(id=1, is_admin=False, first_name="Alice", last_name="Smith", email="alice@example.com")
BOB = SimpleNamespace(id=2, is_admin=False, email="bob@example.com")
ADDR = {"first_name": "Zohaib", "last_name": "Tariq", "street_address": "House 12, Street 4", "city": "Islamabad",
        "country_id": 1, "postal_code": "44000", "phone": "+92 300 1234567"}
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64

TABLES = [m.__table__ for m in [
    catalog.Category, catalog.Brand, catalog.ProductColor, catalog.ProductSize, catalog.Product, catalog.ProductImage,
    catalog.ProductVariant, promo.PromoCode, promo.PromoCodeUsage, cart_models.Cart, cart_models.CartItem,
    cart_models.Wishlist, cart_models.WishlistItem, address.Address, order_models.Order, order_models.OrderItem,
    order_models.OrderStatusHistory, payment_models.PaymentMethod, payment_models.Payment,
    payment_models.PaymentWebhookEvent, payment_models.Refund, shipping.ShippingMethod, shipping.Shipment,
    shipping.ShipmentTracking, return_models.ReturnRequest, return_models.ReturnItem, return_models.ReturnImage,
    engagement.Review, engagement.ReviewImage, engagement.Notification, engagement.NewsletterSubscriber,
    content.Faq, content.WebsiteContent]]


@pytest.fixture()
def env(monkeypatch, tmp_path):
    for k, v in {"DELIVERY_FEE": "15.00", "FREE_DELIVERY_THRESHOLD": "200.00", "CURRENCY": "USD",
                 "REVIEW_MODERATION": "off", "REVIEWS_REQUIRE_PURCHASE": "true"}.items():
        monkeypatch.setenv(k, v)
    from app.utils import storage
    monkeypatch.setattr(storage, "UPLOAD_DIR", tmp_path / "uploads")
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
            c.execute(text("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, email VARCHAR)"))
            c.execute(text("DELETE FROM users"))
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
    notification_service.register_event_handlers(session_factory=Session)
    app = FastAPI()
    register_exception_handlers(app)
    for r in (catalog_router, shopping_router, commerce_router, logistics_router, site_router):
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
    events.clear_subscribers()
    if sqlite:
        Base.metadata.drop_all(engine, tables=TABLES)
        with engine.begin() as c2:
            c2.execute(text("DELETE FROM users"))


def ok(r, code=None):
    assert (r.status_code == code) if code else (r.status_code < 300), r.text
    return r


def seed(env):
    c = env.as_(ADMIN)
    cat = ok(c.post(f"{B}/categories", json={"name": "Tees"})).json()
    brand = ok(c.post(f"{B}/brands", json={"name": "Afriva Basics", "is_featured": True})).json()
    red = ok(c.post(f"{B}/products/colors", json={"name": "Red"})).json()
    s = ok(c.post(f"{B}/products/sizes", json={"name": "S", "sort_order": 1})).json()
    tee = ok(c.post(f"{B}/products", json={
        "name": "Basic Tee", "price": "50.00", "sku": "TEE-001", "category_id": cat["id"], "brand_id": brand["id"],
        "dress_style": "Casual", "is_featured": True, "is_new_arrival": True, "is_top_selling": True,
        "variants": [{"color_id": red["id"], "size_id": s["id"], "stock_quantity": 10}]})).json()
    cap = ok(c.post(f"{B}/products", json={"name": "Plain Cap", "price": "20.00", "sku": "CAP-001",
                                          "category_id": cat["id"], "stock_quantity": 5})).json()
    return SimpleNamespace(tee=tee, cap=cap, red=red["id"], s=s["id"])


def deliver_order(env, d, user=ALICE, tee=1, cap=1):
    c = env.as_(user)
    if not c.get(f"{B}/addresses").json():
        ok(c.post(f"{B}/addresses", json=ADDR), 201)
    if tee:
        ok(c.post(f"{B}/cart/items", json={"product_id": d.tee["id"], "quantity": tee, "color_id": d.red, "size_id": d.s}))
    if cap:
        ok(c.post(f"{B}/cart/items", json={"product_id": d.cap["id"], "quantity": cap}))
    o = ok(c.post(f"{B}/checkout/place-order", json={"payment_method": "cod"}), 201).json()
    a = env.as_(ADMIN)
    ok(a.patch(f"{B}/orders/{o['id']}/status", json={"status": "confirmed"}))
    ok(env.as_(ADMIN).post(f"{B}/shipments/admin/order/{o['id']}/events", json={"status": "shipped"}), 201)
    ok(env.as_(ADMIN).post(f"{B}/shipments/admin/order/{o['id']}/events", json={"status": "delivered"}), 201)
    return o


def review(env, user, product_id, rating=5, **kw):
    return env.as_(user).post(f"{B}/reviews", json={"product_id": product_id, "rating": rating, **kw})


def product(env, pid):
    return env.as_(ADMIN).get(f"{B}/products/{pid}").json()


# ======================= REVIEWS =======================
def test_only_buyers_can_review_and_verified_flag(env):
    d = seed(env)
    e = env.as_(ALICE).get(f"{B}/reviews/eligibility/{d.tee['id']}").json()
    assert e["can_review"] is False and "received" in e["reason"]
    ok(review(env, ALICE, d.tee["id"]), 403)
    deliver_order(env, d, ALICE)
    assert env.as_(ALICE).get(f"{B}/reviews/eligibility/{d.tee['id']}").json()["can_review"] is True
    ok(review(env, BOB, d.tee["id"]), 403)                                  # Bob never bought it
    r = ok(review(env, ALICE, d.tee["id"], 4, title="Nice", body="Soft fabric"), 201).json()
    assert r["is_verified_purchase"] is True and r["reviewer_name"] == "Alice S." and r["status"] == "approved"
    assert r["product_name"] == "Basic Tee" and "user_id" not in r
    assert env.as_(ALICE).get(f"{B}/reviews/eligibility/{d.tee['id']}").json()["has_reviewed"] is True
    ok(review(env, ALICE, d.tee["id"]), 409)                                # one review per product
    ok(review(env, ALICE, 9999), 404)


def test_review_validation(env, monkeypatch):
    d = seed(env)
    deliver_order(env, d)
    for bad in (0, 6, -1):
        ok(review(env, ALICE, d.tee["id"], bad), 422)
    ok(review(env, ALICE, d.tee["id"], 5, body="x" * 3001), 422)
    ok(env.as_(ALICE).post(f"{B}/reviews", json={"rating": 5}), 422)
    ok(env.as_(ALICE).post(f"{B}/reviews", json={"product_id": d.tee["id"], "rating": 5.5}), 422)


def test_non_purchase_reviews_allowed_by_config_but_not_verified(env, monkeypatch):
    d = seed(env)
    monkeypatch.setenv("REVIEWS_REQUIRE_PURCHASE", "false")
    r = ok(review(env, BOB, d.cap["id"], 3), 201).json()
    assert r["is_verified_purchase"] is False and r["reviewer_name"] == "bob"      # falls back to email prefix


def test_rating_aggregates_follow_create_update_delete(env):
    d = seed(env)
    deliver_order(env, d, ALICE)
    deliver_order(env, d, BOB, cap=0)
    a = ok(review(env, ALICE, d.tee["id"], 5), 201).json()
    assert (product(env, d.tee["id"])["average_rating"], product(env, d.tee["id"])["total_reviews"]) == ("5.00", 1)
    b = ok(review(env, BOB, d.tee["id"], 2), 201).json()
    p = product(env, d.tee["id"])
    assert (p["average_rating"], p["total_reviews"]) == ("3.50", 2)
    ok(env.as_(ALICE).patch(f"{B}/reviews/{a['id']}", json={"rating": 3, "title": "Meh"}))
    assert product(env, d.tee["id"])["average_rating"] == "2.50"
    ok(env.as_(BOB).patch(f"{B}/reviews/{a['id']}", json={"rating": 1}), 404)       # not Bob's
    ok(env.as_(BOB).delete(f"{B}/reviews/{a['id']}"), 404)
    ok(env.as_(ALICE).patch(f"{B}/reviews/{a['id']}", json={"rating": None}), 422)
    assert env.as_(BOB).delete(f"{B}/reviews/{b['id']}").status_code == 204
    p = product(env, d.tee["id"])
    assert (p["average_rating"], p["total_reviews"]) == ("3.00", 1)
    assert env.as_(ADMIN).delete(f"{B}/reviews/admin/{a['id']}").status_code == 204
    p = product(env, d.tee["id"])
    assert (p["average_rating"], p["total_reviews"]) == ("0.00", 0)
    ok(env.as_(ALICE).delete(f"{B}/reviews/admin/{a['id']}"), 403)


def test_listing_filter_sort_pagination_and_summary(env, monkeypatch):
    d = seed(env)
    monkeypatch.setenv("REVIEWS_REQUIRE_PURCHASE", "false")
    users = [SimpleNamespace(id=10 + i, is_admin=False, first_name=f"User{i}", last_name="Test") for i in range(5)]
    for u, rating in zip(users, [5, 4, 4, 2, 1]):
        ok(review(env, u, d.tee["id"], rating, title=f"r{rating}"), 201)
    ok(review(env, users[0], d.cap["id"], 3), 201)
    c = env.as_(ALICE)
    allr = c.get(f"{B}/reviews/product/{d.tee['id']}").json()
    assert allr["total"] == 5 and [r["title"] for r in allr["items"]][0] == "r1"      # latest first
    assert [r["rating"] for r in c.get(f"{B}/reviews/product/{d.tee['id']}", params={"sort": "highest"}).json()["items"]][0] == 5
    assert [r["rating"] for r in c.get(f"{B}/reviews/product/{d.tee['id']}", params={"sort": "lowest"}).json()["items"]][0] == 1
    assert c.get(f"{B}/reviews/product/{d.tee['id']}", params={"rating": 4}).json()["total"] == 2
    pg = c.get(f"{B}/reviews/product/{d.tee['id']}", params={"page": 3, "page_size": 2}).json()
    assert (pg["total"], len(pg["items"]), pg["pages"]) == (5, 1, 3)
    ok(c.get(f"{B}/reviews/product/{d.tee['id']}", params={"sort": "random"}), 422)
    ok(c.get(f"{B}/reviews/product/{d.tee['id']}", params={"rating": 7}), 422)
    ok(c.get(f"{B}/reviews/product/9999"), 404)
    s = c.get(f"{B}/reviews/product/{d.tee['id']}/summary").json()
    assert s["distribution"] == {"1": 1, "2": 1, "3": 0, "4": 2, "5": 1} and s["average_rating"] == "3.20" and s["total_reviews"] == 5
    assert c.get(f"{B}/reviews").json()["total"] == 6
    assert c.get(f"{B}/reviews", params={"product_id": d.cap["id"]}).json()["total"] == 1
    assert c.get(f"{B}/reviews", params={"min_rating": 4}).json()["total"] == 3
    assert c.get(f"{B}/reviews", params={"q": "r5"}).json()["total"] == 1
    mine = env.as_(users[0]).get(f"{B}/reviews/mine").json()
    assert mine["total"] == 2


def test_review_images(env):
    d = seed(env)
    deliver_order(env, d)
    r = ok(review(env, ALICE, d.tee["id"]), 201).json()
    url = f"{B}/reviews/{r['id']}/images"
    out = ok(env.as_(ALICE).post(url, files=[("files", ("a.png", io.BytesIO(PNG), "image/png"))]), 201).json()
    assert out["images"][0]["url"].endswith(".png") and "/uploads/reviews/" in out["images"][0]["url"]
    ok(env.as_(ALICE).post(url, files=[("files", ("a.txt", io.BytesIO(b"hello"), "text/plain"))]), 415)
    ok(env.as_(ALICE).post(url, files=[("files", ("x.png", io.BytesIO(b"not an image"), "image/png"))]), 415)
    ok(env.as_(ALICE).post(url, files=[("files", (f"{i}.png", io.BytesIO(PNG), "image/png")) for i in range(5)]), 400)
    ok(env.as_(BOB).post(url, files=[("files", ("a.png", io.BytesIO(PNG), "image/png"))]), 404)
    ok(env.as_(BOB).delete(f"{url}/{out['images'][0]['id']}"), 404)
    gone = ok(env.as_(ALICE).delete(f"{url}/{out['images'][0]['id']}")).json()
    assert gone["images"] == []
    ok(env.as_(ALICE).delete(f"{url}/9999"), 404)


def test_moderation_queue(env, monkeypatch):
    d = seed(env)
    monkeypatch.setenv("REVIEW_MODERATION", "on")
    deliver_order(env, d, ALICE)
    r = ok(review(env, ALICE, d.tee["id"], 5, title="Pending one"), 201).json()
    assert r["status"] == "pending"
    assert env.as_(BOB).get(f"{B}/reviews/product/{d.tee['id']}").json()["total"] == 0       # hidden from public
    assert product(env, d.tee["id"])["total_reviews"] == 0
    assert env.as_(ALICE).get(f"{B}/reviews/mine").json()["items"][0]["status"] == "pending"
    ok(env.as_(ALICE).post(f"{B}/reviews/{r['id']}/approve"), 403)
    q = env.as_(ADMIN).get(f"{B}/reviews/admin/list", params={"status": "pending"}).json()
    assert q["total"] == 1 and q["items"][0]["user_id"] == 1
    ok(env.as_(ADMIN).post(f"{B}/reviews/{r['id']}/reject", json={"reason": "x"}), 422)
    ok(env.as_(ADMIN).post(f"{B}/reviews/{r['id']}/approve"))
    assert product(env, d.tee["id"])["total_reviews"] == 1
    assert env.as_(BOB).get(f"{B}/reviews/product/{d.tee['id']}").json()["total"] == 1
    # editing an approved review sends it back to moderation and removes it from the aggregate
    ed = ok(env.as_(ALICE).patch(f"{B}/reviews/{r['id']}", json={"body": "Updated text"})).json()
    assert ed["status"] == "pending" and product(env, d.tee["id"])["total_reviews"] == 0
    ok(env.as_(ADMIN).post(f"{B}/reviews/{r['id']}/reject", json={"reason": "Contains personal data"}))
    mine = env.as_(ALICE).get(f"{B}/reviews/mine").json()["items"][0]
    assert mine["status"] == "rejected" and mine["moderation_note"] == "Contains personal data"
    assert env.as_(BOB).get(f"{B}/reviews/product/{d.tee['id']}").json()["total"] == 0
    assert env.as_(ADMIN).get(f"{B}/reviews/admin/list", params={"status": "rejected"}).json()["total"] == 1


# ======================= NOTIFICATIONS =======================
def titles(env, user, **params):
    return [n["title"] for n in env.as_(user).get(f"{B}/notifications", params=params).json()["items"]]


def test_order_lifecycle_creates_notifications(env):
    d = seed(env)
    c = env.as_(ALICE)
    ok(c.post(f"{B}/addresses", json=ADDR), 201)
    ok(c.post(f"{B}/cart/items", json={"product_id": d.cap["id"], "quantity": 1}))
    o = ok(c.post(f"{B}/checkout/place-order", json={"payment_method": "cod"}), 201).json()
    assert titles(env, ALICE) == ["Order placed"]
    assert env.as_(ALICE).get(f"{B}/notifications/unread-count").json() == {"unread": 1}
    assert env.as_(BOB).get(f"{B}/notifications").json()["total"] == 0                       # private
    ok(env.as_(ADMIN).patch(f"{B}/orders/{o['id']}/status", json={"status": "confirmed"}))
    ok(env.as_(ADMIN).post(f"{B}/shipments/admin/order/{o['id']}/events", json={"status": "shipped"}), 201)
    ok(env.as_(ADMIN).post(f"{B}/shipments/admin/order/{o['id']}/events", json={"status": "out_for_delivery"}), 201)
    ok(env.as_(ADMIN).post(f"{B}/shipments/admin/order/{o['id']}/events", json={"status": "delivered"}), 201)
    got = titles(env, ALICE)
    assert got[::-1][:1] == ["Order placed"]
    for expected in ("Order confirmed", "Order shipped", "Out for delivery", "Order delivered"):
        assert expected in got, got
    one = env.as_(ALICE).get(f"{B}/notifications", params={"type": "delivery"}).json()
    assert one["total"] == 1 and one["items"][0]["data"]["order_id"] == o["id"]
    ok(env.as_(ALICE).get(f"{B}/notifications", params={"type": "bogus"}), 422)


def test_cancel_payment_and_return_notifications(env):
    d = seed(env)
    c = env.as_(ALICE)
    ok(c.post(f"{B}/addresses", json=ADDR), 201)
    ok(c.post(f"{B}/cart/items", json={"product_id": d.cap["id"], "quantity": 1}))
    o = ok(c.post(f"{B}/checkout/place-order", json={"payment_method": "bank_transfer"}), 201).json()
    pid = o["payment"]["id"]
    ok(env.as_(ALICE).post(f"{B}/payments/{pid}/bank-reference", json={"transfer_reference": "TRX123456"}))
    ok(env.as_(ADMIN).post(f"{B}/payments/{pid}/reject", json={"reason": "Transfer not found"}))
    assert "Payment failed" in titles(env, ALICE)
    ok(env.as_(ALICE).post(f"{B}/payments/{pid}/bank-reference", json={"transfer_reference": "TRX777777"}))
    ok(env.as_(ADMIN).post(f"{B}/payments/{pid}/confirm"))
    assert "Payment received" in titles(env, ALICE)
    ok(env.as_(ALICE).post(f"{B}/orders/{o['id']}/cancel"))
    assert "Order cancelled" in titles(env, ALICE)
    # returns
    d2 = deliver_order(env, d, BOB, tee=0, cap=1)
    item = d2["items"][0]
    r = ok(env.as_(BOB).post(f"{B}/returns", json={"order_id": d2["id"], "reason": "other",
                  "items": [{"order_item_id": item["id"], "quantity": 1}]}), 201).json()
    ok(env.as_(ADMIN).post(f"{B}/returns/{r['id']}/approve", json={}))
    got = titles(env, BOB)
    assert "Return request received" in got and "Return approved" in got


def test_read_state_delete_and_isolation(env):
    d = seed(env)
    deliver_order(env, d, ALICE)
    c = env.as_(ALICE)
    items = c.get(f"{B}/notifications").json()["items"]
    assert len(items) >= 4
    first = items[0]["id"]
    assert ok(env.as_(ALICE).post(f"{B}/notifications/{first}/read")).json()["is_read"] is True
    unread = env.as_(ALICE).get(f"{B}/notifications/unread-count").json()["unread"]
    assert unread == len(items) - 1
    assert env.as_(ALICE).get(f"{B}/notifications", params={"unread_only": True}).json()["total"] == unread
    ok(env.as_(BOB).post(f"{B}/notifications/{items[1]['id']}/read"), 404)
    ok(env.as_(BOB).delete(f"{B}/notifications/{items[1]['id']}"), 404)
    assert env.as_(ALICE).post(f"{B}/notifications/read-all").json() == {"unread": 0}
    assert env.as_(ALICE).delete(f"{B}/notifications/{first}").status_code == 204
    ok(env.as_(ALICE).delete(f"{B}/notifications/{first}"), 404)
    assert env.as_(ALICE).get(f"{B}/notifications", params={"page": 1, "page_size": 2}).json()["pages"] >= 2


def test_admin_send_and_list(env):
    ok(env.as_(ALICE).post(f"{B}/notifications/admin/send", json={"user_id": 1, "title": "Hi", "message": "Welcome!"}), 403)
    n = ok(env.as_(ADMIN).post(f"{B}/notifications/admin/send",
                               json={"user_id": 1, "title": "Sale starts", "message": "20% off tomorrow"}), 201).json()
    assert n["type"] == "system" and env.as_(ALICE).get(f"{B}/notifications/unread-count").json()["unread"] == 1
    ok(env.as_(ADMIN).post(f"{B}/notifications/admin/send", json={"user_id": 1, "title": "X", "message": "short"}), 422)
    assert env.as_(ADMIN).get(f"{B}/notifications/admin/list", params={"user_id": 1}).json()["total"] == 1
    ok(env.as_(ALICE).get(f"{B}/notifications/admin/list"), 403)


def test_review_reminders_are_deduplicated_and_skip_reviewed_products(env):
    d = seed(env)
    o = deliver_order(env, d, ALICE)
    assert env.as_(ADMIN).post(f"{B}/notifications/admin/review-reminders", params={"days": 3}).json() == {"created": 0}
    with env.Sess() as db:                                                   # delivered 5 days ago
        row = db.scalar(select(order_models.OrderStatusHistory).where(
            order_models.OrderStatusHistory.order_id == o["id"], order_models.OrderStatusHistory.to_status == "delivered"))
        row.created_at = datetime.now(timezone.utc) - timedelta(days=5)
        db.commit()
    ok(env.as_(ALICE).post(f"{B}/notifications/admin/review-reminders"), 403)
    ok(review(env, ALICE, d.tee["id"], 5), 201)                              # already reviewed the tee
    assert env.as_(ADMIN).post(f"{B}/notifications/admin/review-reminders", params={"days": 3}).json() == {"created": 1}
    rem = env.as_(ALICE).get(f"{B}/notifications", params={"type": "review_reminder"}).json()
    assert rem["total"] == 1 and rem["items"][0]["data"]["product_id"] == d.cap["id"]
    assert "Plain Cap" in rem["items"][0]["message"]
    assert env.as_(ADMIN).post(f"{B}/notifications/admin/review-reminders", params={"days": 3}).json() == {"created": 0}


# ======================= NEWSLETTER =======================
def test_newsletter_subscribe_unsubscribe_flow(env):
    c = env.client
    r = c.post(f"{B}/newsletter/subscribe", json={"email": "  Fan@Example.COM "})
    assert r.status_code == 201 and r.json()["status"] == "subscribed"
    dup = c.post(f"{B}/newsletter/subscribe", json={"email": "fan@example.com"})
    assert dup.status_code == 200 and dup.json()["status"] == "already_subscribed"
    for bad in ("not-an-email", "a@b", "@example.com", "x" * 250 + "@e.com", ""):
        assert c.post(f"{B}/newsletter/subscribe", json={"email": bad}).status_code == 422
    assert env.as_(ADMIN).get(f"{B}/newsletter/admin/subscribers").json()["total"] == 1
    with env.Sess() as db:
        token = db.scalar(select(engagement.NewsletterSubscriber.unsubscribe_token))
    assert env.client.post(f"{B}/newsletter/unsubscribe", json={"token": "x" * 20}).status_code == 404
    assert env.client.post(f"{B}/newsletter/unsubscribe", json={"token": "short"}).status_code == 422
    assert env.client.post(f"{B}/newsletter/unsubscribe", json={"token": token}).status_code == 204
    assert env.client.post(f"{B}/newsletter/unsubscribe", json={"token": token}).status_code == 204   # idempotent
    st = env.as_(ADMIN).get(f"{B}/newsletter/admin/stats").json()
    assert st == {"active": 0, "unsubscribed": 1, "total": 1}
    back = env.client.post(f"{B}/newsletter/subscribe", json={"email": "fan@example.com"})
    assert back.status_code == 200 and back.json()["status"] == "resubscribed"
    assert env.as_(ADMIN).get(f"{B}/newsletter/admin/stats").json()["active"] == 1


def test_newsletter_unsubscribe_me_and_admin_tools(env):
    env.client.post(f"{B}/newsletter/subscribe", json={"email": "alice@example.com"})
    env.client.post(f"{B}/newsletter/subscribe", json={"email": "other@example.com"})
    assert env.as_(ALICE).post(f"{B}/newsletter/unsubscribe-me").status_code == 204
    ok(env.as_(BOB).post(f"{B}/newsletter/unsubscribe-me"), 404)                    # bob@ never subscribed
    ok(env.as_(ALICE).get(f"{B}/newsletter/admin/subscribers"), 403)
    a = env.as_(ADMIN)
    assert a.get(f"{B}/newsletter/admin/subscribers", params={"status": "unsubscribed"}).json()["total"] == 1
    assert a.get(f"{B}/newsletter/admin/subscribers", params={"q": "other"}).json()["total"] == 1
    sid = a.get(f"{B}/newsletter/admin/subscribers", params={"q": "other"}).json()["items"][0]["id"]
    assert "unsubscribe_token" not in a.get(f"{B}/newsletter/admin/subscribers").json()["items"][0]
    assert env.as_(ADMIN).delete(f"{B}/newsletter/admin/subscribers/{sid}").status_code == 204
    ok(env.as_(ADMIN).delete(f"{B}/newsletter/admin/subscribers/{sid}"), 404)


# ======================= WEBSITE CONTENT =======================
def test_faq_management(env):
    a = env.as_(ADMIN)
    f1 = ok(a.post(f"{B}/content/faqs", json={"question": "How long is delivery?", "answer": "3-7 days.",
                                                "category": "Delivery", "sort_order": 2}), 201).json()
    ok(env.as_(ADMIN).post(f"{B}/content/faqs", json={"question": "Can I return an item?", "answer": "Yes, within 14 days.",
                                                       "category": "Returns", "sort_order": 1}), 201)
    ok(env.as_(ADMIN).post(f"{B}/content/faqs", json={"question": "Secret draft question", "answer": "Not yet.",
                                                       "is_published": False}), 201)
    ok(env.as_(ADMIN).post(f"{B}/content/faqs", json={"question": "Bad one here", "answer": "<script>alert(1)</script>"}), 422)
    ok(env.as_(ADMIN).post(f"{B}/content/faqs", json={"question": "Hi", "answer": "short question"}), 422)
    ok(env.as_(ALICE).post(f"{B}/content/faqs", json={"question": "Hacked question", "answer": "x y"}), 403)
    pub = env.client.get(f"{B}/content/faqs").json()
    assert pub["total"] == 2 and [i["category"] for i in pub["items"]] == ["Returns", "Delivery"]      # sorted by sort_order
    assert env.client.get(f"{B}/content/faqs", params={"category": "delivery"}).json()["total"] == 1
    assert env.client.get(f"{B}/content/faqs", params={"q": "return"}).json()["total"] == 1
    assert env.as_(ADMIN).get(f"{B}/content/faqs/admin").json()["total"] == 3
    ok(env.as_(ALICE).get(f"{B}/content/faqs/admin"), 403)
    upd = ok(env.as_(ADMIN).patch(f"{B}/content/faqs/{f1['id']}", json={"answer": "2-5 working days.", "is_published": False})).json()
    assert upd["answer"] == "2-5 working days." and env.client.get(f"{B}/content/faqs").json()["total"] == 1
    assert env.as_(ADMIN).delete(f"{B}/content/faqs/{f1['id']}").status_code == 204
    ok(env.as_(ADMIN).delete(f"{B}/content/faqs/{f1['id']}"), 404)
    ok(env.as_(ADMIN).patch(f"{B}/content/faqs/9999", json={"sort_order": 1}), 404)


def test_pages_draft_publish_and_validation(env):
    body = {"slug": "privacy-policy", "page_type": "privacy_policy", "title": "Privacy Policy", "body": "We respect your privacy."}
    ok(env.as_(ALICE).post(f"{B}/content/pages", json=body), 403)
    page = ok(env.as_(ADMIN).post(f"{B}/content/pages", json=body), 201).json()
    assert page["is_published"] is False and page["published_at"] is None
    ok(env.as_(ADMIN).post(f"{B}/content/pages", json=body), 409)
    for bad in ({"slug": "Bad Slug"}, {"slug": "x"}, {"page_type": "nonsense"}, {"body": "hi <script>x()</script>"},
                {"body": "<img src=x onerror=alert(1)>"}, {"body": "[click](javascript:alert(1))"}):
        ok(env.as_(ADMIN).post(f"{B}/content/pages", json={**body, "slug": "other-page", **bad}), 422)
    ok(env.client.get(f"{B}/content/pages/privacy-policy"), 404)                        # draft hidden
    assert env.client.get(f"{B}/content/pages").json() == []
    assert env.as_(ADMIN).get(f"{B}/content/pages/admin/privacy-policy").json()["title"] == "Privacy Policy"
    ok(env.as_(ALICE).get(f"{B}/content/pages/admin/privacy-policy"), 403)
    pub = ok(env.as_(ADMIN).post(f"{B}/content/pages/privacy-policy/publish")).json()
    assert pub["is_published"] is True and pub["published_at"]
    assert env.client.get(f"{B}/content/pages/privacy-policy").json()["body"] == "We respect your privacy."
    upd = ok(env.as_(ADMIN).patch(f"{B}/content/pages/privacy-policy", json={"body": "Updated policy text."})).json()
    assert upd["body"] == "Updated policy text." and upd["is_published"] is True
    ok(env.as_(ADMIN).post(f"{B}/content/pages", json={"slug": "support", "page_type": "support_info", "title": "Customer Support",
        "extra": {"email": "help@afriva.example", "phone": "+92 300 0000000", "hours": "Mon-Fri 9-6"}, "is_published": True}), 201)
    assert [p["slug"] for p in env.client.get(f"{B}/content/pages").json()] == ["privacy-policy", "support"]
    assert [p["slug"] for p in env.client.get(f"{B}/content/pages", params={"type": "support_info"}).json()] == ["support"]
    assert env.client.get(f"{B}/content/pages/support").json()["extra"]["hours"] == "Mon-Fri 9-6"
    ok(env.as_(ADMIN).post(f"{B}/content/pages/privacy-policy/unpublish"))
    ok(env.client.get(f"{B}/content/pages/privacy-policy"), 404)
    assert env.as_(ADMIN).delete(f"{B}/content/pages/support").status_code == 204
    ok(env.as_(ADMIN).delete(f"{B}/content/pages/support"), 404)


# ======================= HOMEPAGE =======================
def test_homepage_empty_database_returns_empty_sections(env):
    h = ok(env.client.get(f"{B}/home")).json()
    assert h["banner"] is None and h["new_arrivals"] == [] and h["reviews"] == [] and h["dress_styles"] == []
    assert h["stats"] == {"customers": 0, "products": 0, "brands": 0, "reviews": 0}


def test_homepage_is_built_from_the_database(env):
    d = seed(env)
    ok(env.as_(ADMIN).post(f"{B}/content/pages", json={
        "slug": "signup-banner", "page_type": "banner", "title": "Sign up and get 20% off your first order",
        "extra": {"cta_text": "Sign Up", "cta_url": "/register", "discount_percent": 20}, "is_published": True}), 201)
    ok(env.as_(ADMIN).post(f"{B}/content/pages", json={"slug": "old-banner", "page_type": "banner", "title": "Draft banner"}), 201)
    deliver_order(env, d, ALICE)
    ok(review(env, ALICE, d.tee["id"], 5, title="Love it", body="Perfect"), 201)
    ok(env.as_(ADMIN).post(f"{B}/brands", json={"name": "Hidden Brand"}), 201)
    try:
        with env.Sess() as db:
            db.execute(text("INSERT INTO users (id, email) VALUES (101, 'u1@example.com'), (102, 'u2@example.com')"))
            db.commit()
        customers = 2
    except Exception:  # real users table has more required columns; the count is checked only on the stub table
        customers = None
    h = ok(env.client.get(f"{B}/home")).json()
    assert h["banner"]["slug"] == "signup-banner" and h["banner"]["extra"]["discount_percent"] == 20
    assert [p["name"] for p in h["new_arrivals"]] == ["Basic Tee"] and [p["name"] for p in h["featured_products"]] == ["Basic Tee"]
    assert [p["name"] for p in h["top_sellers"]] == ["Basic Tee", "Plain Cap"]       # flagged first, then sold items
    assert [b["name"] for b in h["featured_brands"]] == ["Afriva Basics"]
    assert [c["name"] for c in h["categories"]] == ["Tees"] and h["dress_styles"] == ["Casual"]
    assert h["reviews"][0]["title"] == "Love it" and h["reviews"][0]["reviewer_name"] == "Alice S."
    assert h["stats"]["products"] == 2 and h["stats"]["brands"] == 2 and h["stats"]["reviews"] == 1
    if customers is not None:
        assert h["stats"]["customers"] == customers
    assert h["new_arrivals"][0]["average_rating"] == "5.00" and h["new_arrivals"][0]["total_reviews"] == 1
    assert env.client.get(f"{B}/home/stats").json()["products"] == 2
    ok(env.client.get(f"{B}/home", params={"limit": 0}), 422)
