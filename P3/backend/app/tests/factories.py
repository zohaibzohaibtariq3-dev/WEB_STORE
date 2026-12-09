"""Tiny helpers that build valid rows for model tests."""
import itertools
from contextlib import contextmanager
from decimal import Decimal

from app.models import (Address, Brand, Category, Country, Order, PaymentMethod, Product,
                        ProductColor, ProductSize, ProductVariant, Role, User)
from app.models.enums import PaymentMethodType

_n = itertools.count(1)
_country_n = itertools.count(1)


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
    pm = PaymentMethod(code=f"cod{uid()}", name="COD", type=PaymentMethodType.CASH_ON_DELIVERY)
    db.add(pm); db.flush()
    return pm


def make_address(db, user, country=None, **kw):
    country = country or make_country(db)
    a = Address(user_id=user.id, first_name="A", last_name="B", street_address="1 Road", city="City",
                country_id=country.id, postal_code="12345", phone_number="+10000000", **kw)
    db.add(a); db.flush()
    return a


def make_order(db, user=None, **kw):
    user = user or make_user(db)
    pm = make_payment_method(db)
    vals = dict(order_number=f"AFR-{uid():06d}", user_id=user.id, payment_method_id=pm.id,
                subtotal=Decimal("100.00"), discount_amount=Decimal("10.00"),
                delivery_fee=Decimal("5.00"), total_amount=Decimal("95.00"),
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
