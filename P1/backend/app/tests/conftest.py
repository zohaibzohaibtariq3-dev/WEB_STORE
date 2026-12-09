import os

# Must happen BEFORE the app is imported so tests can never hit the dev database.
os.environ["ENVIRONMENT"] = "testing"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.database import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402

assert engine.url.database and "test" in engine.url.database, (
    f"Refusing to run tests against non-test database: {engine.url.database}"
)
assert settings.ENVIRONMENT == "testing"


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()
