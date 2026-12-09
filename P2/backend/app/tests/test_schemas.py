from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.auth import ChangePasswordRequest, RegisterRequest, ResetPasswordRequest
from app.schemas.cart import CartItemAdd
from app.schemas.order import PlaceOrderRequest
from app.schemas.product import ProductCreate, ProductFilter
from app.schemas.promo import PromoCodeCreate
from app.schemas.review import ReviewCreate

REG = dict(email="Amina@Example.com", username="amina_k", brand_name="Amina", country_id=1,
           phone_number="+923001234567", password="Str0ngPass", confirm_password="Str0ngPass")


def test_register_ok_and_email_lowercased():
    assert RegisterRequest(**REG).email == "amina@example.com"


@pytest.mark.parametrize("patch", [
    {"confirm_password": "Different1"}, {"password": "weakpass", "confirm_password": "weakpass"},
    {"username": "a b"}, {"phone_number": "abc"}, {"country_id": 0}, {"unknown": 1},
])
def test_register_rejects_bad_input(patch):
    with pytest.raises(ValidationError):
        RegisterRequest(**{**REG, **patch})


def test_password_reset_and_change_rules():
    with pytest.raises(ValidationError):
        ResetPasswordRequest(token="t", new_password="Str0ngPass", confirm_password="nope")
    with pytest.raises(ValidationError):
        ChangePasswordRequest(current_password="Str0ngPass", new_password="Str0ngPass", confirm_password="Str0ngPass")
    assert ChangePasswordRequest(current_password="Old1Pass!", new_password="Str0ngPass", confirm_password="Str0ngPass")


def test_cart_add_never_accepts_prices():
    assert CartItemAdd(variant_id=1, quantity=2).quantity == 2
    with pytest.raises(ValidationError):
        CartItemAdd(variant_id=1, quantity=1, price=1)
    with pytest.raises(ValidationError):
        CartItemAdd(variant_id=1, quantity=0)


def test_place_order_rejects_client_totals():
    base = dict(address_id=1, payment_method_code="cod", shipping_method_code="std", idempotency_key="key-123456")
    assert PlaceOrderRequest(**base)
    for bad in ("total", "total_amount", "delivery_fee", "discount"):
        with pytest.raises(ValidationError):
            PlaceOrderRequest(**base, **{bad: "0.01"})


def test_product_create_validations():
    v = dict(color_id=1, size_id=1, sku="V1", stock_quantity=3)
    base = dict(name="Tee", price=Decimal("20"), sku="P1", category_id=1, brand_id=1, variants=[v])
    assert ProductCreate(**base)
    with pytest.raises(ValidationError):
        ProductCreate(**{**base, "discounted_price": Decimal("25")})
    with pytest.raises(ValidationError):
        ProductCreate(**{**base, "variants": []})
    with pytest.raises(ValidationError):
        ProductCreate(**{**base, "variants": [v, {**v, "sku": "V2"}]})  # same color/size
    with pytest.raises(ValidationError):
        ProductCreate(**{**base, "price": Decimal("10.999")})  # >2 decimals


def test_money_is_not_float():
    assert isinstance(ProductCreate(name="T", price="19.99", sku="P", category_id=1, brand_id=1,
                                    variants=[dict(color_id=1, size_id=1, sku="V", stock_quantity=1)]).price, Decimal)


def test_product_filter_price_range_and_rating():
    with pytest.raises(ValidationError):
        ProductFilter(min_price=Decimal("50"), max_price=Decimal("10"))
    with pytest.raises(ValidationError):
        ProductFilter(min_rating=6)
    assert ProductFilter().sort.value == "popular"


def test_promo_validations():
    ok = PromoCodeCreate(code="save10", discount_type="percentage", discount_value=Decimal("10"))
    assert ok.code == "SAVE10"
    with pytest.raises(ValidationError):
        PromoCodeCreate(code="BIG", discount_type="percentage", discount_value=Decimal("101"))
    with pytest.raises(ValidationError):
        PromoCodeCreate(code="BAD", discount_type="fixed", discount_value=Decimal("5"),
                        starts_at="2026-02-01T00:00:00Z", expires_at="2026-01-01T00:00:00Z")


def test_review_rating_bounds():
    assert ReviewCreate(product_id=1, rating=5)
    for r in (0, 6):
        with pytest.raises(ValidationError):
            ReviewCreate(product_id=1, rating=r)
