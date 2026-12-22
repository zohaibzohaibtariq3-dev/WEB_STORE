"""Tiny helpers that build valid rows for model tests."""
import itertools
from contextlib import contextmanager
from decimal import Decimal
from sqlalchemy import text

from app.models import (Address, Brand, Category, Country, Order, PaymentMethod, Product,
                        ProductColor, ProductSize, ProductVariant, Role, User)
from app.models.enums import PaymentMethodType

_n = itertools.count(1)
_country_n = itertools.count(1)


def seed_postgres_api_rows(engine):
    """Seed FK targets for API tests that use mocked users with fixed IDs."""
    with engine.begin() as connection:
        connection.execute(text("INSERT INTO roles (id, name) VALUES (1, 'customer'), (2, 'admin')"))
        connection.execute(text(
            "INSERT INTO countries (id, name, iso2, iso3, dial_code) "
            "VALUES (1, 'Pakistan', 'PK', 'PAK', '+92')"
        ))
        connection.execute(text(
            "INSERT INTO users (id, email, username, account_type, hashed_password, role_id, is_active, is_email_verified) "
            "VALUES (1, 'alice@example.com', 'alice', 'personal', 'test-hash', 1, true, true), "
            "(2, 'bob@example.com', 'bob', 'personal', 'test-hash', 1, true, true), "
            "(99, 'admin@example.com', 'root', 'personal', 'test-hash', 2, true, true)"
        ))
        for table in ("roles", "countries", "users"):
            connection.execute(text(
                f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                f"GREATEST((SELECT COALESCE(MAX(id), 1) FROM {table}), 1), true)"
            ))


def uid() -> int:
    return next(_n)


def make_role(db, name=None):
    r = Role(name=name or f"role{uid()}")
    db.add(r); db.flush()
    return r


def make_country(db):
    n = next(_country_n)
    # lowercase iso2 can never collide with the real (uppercase) ISO codes loaded from the dataset
    c = Country(name=f"Land{n}", iso2=f"{chr(97 + n % 26)}{chr(97 + (n // 26) % 26)}", dial_code="+1")
    db.add(c); db.flush()
    return c


def make_user(db, **kw):
    n = uid()
    role = kw.pop("role", None) or make_role(db)
    u = User(email=kw.pop("email", f"user{n}@example.com"), username=kw.pop("username", f"user{n}"),
             hashed_password="x", role_id=role.id, **kw)
    db.add(u); db.flush()
    return u


def make_catalog(db):
    n = uid()
    cat = Category(name=f"Cat{n}", slug=f"cat-{n}")
    brand = Brand(name=f"Brand{n}", slug=f"brand-{n}")
    color = ProductColor(name=f"Color{n}", hex_code="#112233")
    size = ProductSize(name=f"S{n}")
    db.add_all([cat, brand, color, size]); db.flush()
    return cat, brand, color, size


def make_product(db, price="100.00", discounted=None, **kw):
    cat, brand, color, size = make_catalog(db)
    n = uid()
    p = Product(name=kw.pop("name", f"Tee {n}"), slug=f"tee-{n}", sku=f"SKU-{n}",
                price=Decimal(price), discounted_price=Decimal(discounted) if discounted else None,
                category_id=cat.id, brand_id=brand.id, **kw)
    db.add(p); db.flush()
    v = ProductVariant(product_id=p.id, color_id=color.id, size_id=size.id, sku=f"V-{n}", stock_quantity=5)
    db.add(v); db.flush()
    return p, v, color, size


def make_payment_method(db):
    pm = PaymentMethod(code=f"cod{uid()}", name="COD")
    db.add(pm); db.flush()
    return pm


def make_address(db, user, country=None, **kw):
    country = country or make_country(db)
    a = Address(user_id=user.id, first_name="A", last_name="B", street_address="1 Road", city="City",
                country_id=country.id, postal_code="12345", phone="+10000000", **kw)
    db.add(a); db.flush()
    return a


def make_order(db, user=None, **kw):
    user = user or make_user(db)
    vals = dict(order_number=f"AFR-{uid():06d}", user_id=user.id, payment_method="cod",
                subtotal=Decimal("100.00"), discount_total=Decimal("10.00"),
                delivery_fee=Decimal("5.00"), total=Decimal("95.00"), currency="USD",
                shipping_address={"city": "X"})
    vals.update(kw)
    o = Order(**vals)
    db.add(o); db.flush()
    return o


@contextmanager
def integrity_error(db):
    """Expect a DB constraint violation; only the inner savepoint is rolled back, setup rows survive."""
    import pytest
    from sqlalchemy.exc import IntegrityError
    with pytest.raises(IntegrityError):
        with db.begin_nested():
            yield
