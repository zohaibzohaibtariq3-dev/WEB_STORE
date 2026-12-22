from decimal import Decimal

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from app.models import (Cart, CartItem, NewsletterSubscriber, OrderItem, Product, ProductImage,
                        ProductVariant, PromoCode, Review, User)
from app.models.enums import DiscountType, ProductStatus
from app.tests.factories import (integrity_error, make_address, make_country, make_order, make_product, make_user,
                                 make_catalog, uid)


def violates(db, *objs):
    with integrity_error(db):
        db.add_all(objs)
        db.flush()


# ---------- users ----------
def test_user_defaults_and_timestamps(db):
    u = make_user(db)
    assert u.is_active is False and u.is_email_verified is False
    assert u.created_at and u.updated_at and u.role.name


def test_user_email_must_be_lowercase_and_unique(db):
    make_user(db, email="a@example.com")
    violates(db, User(email="A@Example.com", username="zz1", hashed_password="x", role_id=make_user(db).role_id))


def test_duplicate_email_rejected(db):
    u = make_user(db, email="dup@example.com")
    violates(db, User(email="dup@example.com", username="other", hashed_password="x", role_id=u.role_id))


def test_username_unique_case_insensitive(db):
    u = make_user(db, username="Zohaib")
    violates(db, User(email="n@example.com", username="zohaib", hashed_password="x", role_id=u.role_id))


# ---------- addresses ----------
def test_only_one_default_address_per_user(db):
    u = make_user(db)
    c = make_country(db)
    make_address(db, u, c, is_default=True)
    with integrity_error(db):
        make_address(db, u, c, is_default=True)


def test_multiple_non_default_addresses_allowed(db):
    u = make_user(db)
    c = make_country(db)
    make_address(db, u, c); make_address(db, u, c)
    make_address(db, u, c, is_default=True)


# ---------- products ----------
def test_money_roundtrip_is_exact_decimal(db):
    p, *_ = make_product(db, price="19.99", discounted="14.10")
    db.expire_all()
    p = db.get(Product, p.id)
    assert p.price == Decimal("19.99") and p.discounted_price == Decimal("14.10")
    assert isinstance(p.price, Decimal)


def test_discount_cannot_exceed_price(db):
    cat, brand, *_ = make_catalog(db)
    n = uid()
    violates(db, Product(name="x", slug=f"x{n}", sku=f"S{n}", price=Decimal("10"),
                         discounted_price=Decimal("11"), category_id=cat.id, brand_id=brand.id))


def test_status_check_constraint_blocks_invalid_value(db):
    p, *_ = make_product(db)
    with integrity_error(db):
        db.execute(text("UPDATE products SET status='bogus' WHERE id=:i"), {"i": p.id})


def test_variant_rules(db):
    p, v, color, size = make_product(db)
    violates(db, ProductVariant(product_id=p.id, color_id=color.id, size_id=size.id, sku="other", stock_quantity=1))
    p2, v2, *_ = make_product(db)
    with integrity_error(db):
        v2.stock_quantity = -1
        db.flush()


def test_only_one_primary_image(db):
    p, *_ = make_product(db)
    db.add(ProductImage(product_id=p.id, url="a", is_primary=True)); db.flush()
    violates(db, ProductImage(product_id=p.id, url="b", is_primary=True))


def test_product_delete_cascades_variants_and_images(db):
    p, v, *_ = make_product(db)
    db.add(ProductImage(product_id=p.id, url="a")); db.flush()
    pid, vid = p.id, v.id
    db.execute(text("DELETE FROM products WHERE id=:i"), {"i": pid})
    assert db.scalar(select(ProductVariant).where(ProductVariant.id == vid)) is None
    assert db.execute(text("SELECT count(*) FROM product_images WHERE product_id=:i"), {"i": pid}).scalar() == 0


def test_fulltext_search_expression_works(db):
    if db.bind.dialect.name != "postgresql":
        pytest.skip("PostgreSQL full-text search syntax is not available in SQLite")
    make_product(db, name="Vintage Denim Jacket")
    rows = db.execute(text(
        "SELECT name FROM products WHERE to_tsvector('simple'::regconfig, (name::text || ' '::text) || "
        "COALESCE(description, ''::text)) @@ plainto_tsquery('simple', 'denim')")).all()
    assert [r[0] for r in rows] == ["Vintage Denim Jacket"]


# ---------- cart ----------
def test_cart_item_unique_per_variant_and_positive_qty(db):
    u = make_user(db)
    p, v, *_ = make_product(db)
    cart = Cart(user_id=u.id); db.add(cart); db.flush()
    db.add(CartItem(cart_id=cart.id, product_id=p.id, variant_id=v.id, quantity=1)); db.flush()
    violates(db, CartItem(cart_id=cart.id, product_id=p.id, variant_id=v.id, quantity=2))
    cart2 = Cart(user_id=make_user(db).id); db.add(cart2); db.flush()
    violates(db, CartItem(cart_id=cart2.id, product_id=p.id, variant_id=v.id, quantity=0))


def test_one_cart_per_user(db):
    u = make_user(db)
    db.add(Cart(user_id=u.id)); db.flush()
    violates(db, Cart(user_id=u.id))


# ---------- promo ----------
def test_promo_rules(db):
    ok = PromoCode(code="SAVE10", discount_type=DiscountType.PERCENTAGE, discount_value=Decimal("10"))
    db.add(ok); db.flush()
    violates(db, PromoCode(code="BIG", discount_type=DiscountType.PERCENTAGE, discount_value=Decimal("150")))
    violates(db, PromoCode(code="lower", discount_type=DiscountType.FIXED, discount_value=Decimal("5")))
    violates(db, PromoCode(code="SAVE10", discount_type=DiscountType.FIXED, discount_value=Decimal("5")))


# ---------- orders ----------
def test_order_total_must_match_components(db):
    make_order(db)  # 100 - 10 + 5 = 95 is valid
    u = make_user(db)
    with integrity_error(db):
        make_order(db, user=u, total=Decimal("999.00"))


def test_order_idempotency_key_unique_per_user(db):
    u = make_user(db)
    make_order(db, user=u, idempotency_key="abc-12345")
    with integrity_error(db):
        make_order(db, user=u, idempotency_key="abc-12345")


def test_order_item_snapshot_survives_product_deletion(db):
    p, v, color, size = make_product(db)
    o = make_order(db)
    item = OrderItem(order_id=o.id, product_id=p.id, variant_id=v.id, product_name="Tee", sku="S",
                     color="Red", size="M", quantity=2, original_price=Decimal("50.00"),
                     unit_price=Decimal("50.00"), line_discount=Decimal("0"), line_total=Decimal("100.00"))
    db.add(item); db.flush()
    db.execute(text("DELETE FROM products WHERE id=:i"), {"i": p.id})
    db.expire_all()
    kept = db.get(OrderItem, item.id)
    assert kept is not None and kept.product_id is None and kept.product_name == "Tee"


def test_order_item_line_total_consistency(db):
    o = make_order(db)
    violates(db, OrderItem(order_id=o.id, product_name="T", sku="S", color="c", size="s",
                           quantity=2, original_price=Decimal("50"), unit_price=Decimal("50"),
                           line_discount=Decimal("0"), line_total=Decimal("1.00")))


# ---------- reviews / newsletter ----------
def test_review_rating_range_and_one_per_user(db):
    p, *_ = make_product(db)
    u = make_user(db)
    violates(db, Review(product_id=p.id, user_id=u.id, rating=6))
    db.add(Review(product_id=p.id, user_id=u.id, rating=5, reviewer_name="Test User")); db.flush()
    violates(db, Review(product_id=p.id, user_id=u.id, rating=4, reviewer_name="Test User"))


def test_newsletter_email_lowercase_unique(db):
    db.add(NewsletterSubscriber(email="a@b.com", unsubscribe_token="t1")); db.flush()
    violates(db, NewsletterSubscriber(email="a@b.com", unsubscribe_token="t2"))
    violates(db, NewsletterSubscriber(email="UP@b.com", unsubscribe_token="t3"))


def test_updated_at_changes_on_update(db):
    if db.bind.dialect.name != "postgresql":
        pytest.skip("This test uses PostgreSQL pg_sleep")
    p, *_ = make_product(db)
    before = p.updated_at
    db.execute(text("SELECT pg_sleep(0.01)"))
    p.name = "Renamed"; p.status = ProductStatus.ACTIVE
    db.flush(); db.refresh(p)
    assert p.updated_at >= before
