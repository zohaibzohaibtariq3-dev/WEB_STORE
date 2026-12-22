from alembic import command
from sqlalchemy import inspect

from app.core.database import Base, engine

SPEC_TABLES = """users roles user_sessions email_verification_tokens password_reset_tokens countries
addresses categories brands products product_images product_variants product_colors product_sizes carts
cart_items wishlists wishlist_items promo_codes promo_code_usages orders order_items order_status_history
payments payment_methods refunds shipments shipment_tracking reviews review_images notifications
newsletter_subscribers faqs website_content return_requests""".split()


def test_every_required_table_exists_in_database():
    existing = set(inspect(engine).get_table_names())
    assert not [t for t in SPEC_TABLES if t not in existing]


def test_models_and_database_agree():
    assert set(Base.metadata.tables) <= set(inspect(engine).get_table_names())


def test_no_schema_drift_between_models_and_migrations(migrated_database):
    if engine.dialect.name == "sqlite" or __import__("os").environ.get("AFRIVA_TEST_POSTGRES") == "1":
        import pytest
        pytest.skip("Test schema uses SQLAlchemy metadata; Alembic validation is run separately")
    # raises CommandError if autogenerate would produce any new operation
    command.check(migrated_database)


def test_money_columns_are_numeric_not_float():
    from sqlalchemy import Float, Numeric
    for table in Base.metadata.tables.values():
        for col in table.columns:
            assert not isinstance(col.type, Float), f"{table.name}.{col.name} uses float"
    assert isinstance(Base.metadata.tables["products"].c.price.type, Numeric)
    assert isinstance(Base.metadata.tables["orders"].c.total.type, Numeric)
