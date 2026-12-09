import os

# Must happen BEFORE the app is imported so tests can never hit the dev database.
os.environ["ENVIRONMENT"] = "testing"

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.database import engine  # noqa: E402
from app.main import app  # noqa: E402

assert engine.url.database and "test" in engine.url.database, (
    f"Refusing to run tests against non-test database: {engine.url.database}"
)
assert settings.ENVIRONMENT == "testing"


@pytest.fixture(scope="session", autouse=True)
def migrated_database():
    """Build the test schema from the real Alembic migrations (and test downgrade -> upgrade)."""
    cfg = Config("alembic.ini")
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    yield cfg


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def db():
    """Session wrapped in an outer transaction that is always rolled back: tests never leak data."""
    connection = engine.connect()
    outer = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False)
    try:
        yield session
    finally:
        session.close()
        outer.rollback()
        connection.close()
