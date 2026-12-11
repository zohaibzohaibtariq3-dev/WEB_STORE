import os

# Must happen BEFORE the app is imported so tests can never hit the dev database.
os.environ["ENVIRONMENT"] = "testing"
os.environ["RATE_LIMIT_ENABLED"] = "false"  # rate-limit tests switch it on explicitly

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.database import engine, get_db  # noqa: E402
from app.emails import sender as email_sender  # noqa: E402
from app.main import app  # noqa: E402
from app.middleware.rate_limit import limiter  # noqa: E402
from app.services.country_service import load_countries  # noqa: E402

assert engine.url.database and "test" in engine.url.database, (
    f"Refusing to run tests against non-test database: {engine.url.database}"
)
assert settings.ENVIRONMENT == "testing"


@pytest.fixture(scope="session", autouse=True)
def migrated_database():
    """Build the test schema from the real Alembic migrations (or Base.metadata on SQLite),
    then load the countries dataset once."""
    cfg = Config("alembic.ini")
    if engine.dialect.name == "sqlite":
        from app.models import Base, Role
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
        with Session(engine) as s:
            for name in ("customer", "admin"):
                if not s.query(Role).filter_by(name=name).first():
                    s.add(Role(name=name))
            s.commit()
    else:
        command.downgrade(cfg, "base")
        command.upgrade(cfg, "head")
    with Session(engine) as s:
        load_countries(s)
    yield cfg


@pytest.fixture(autouse=True)
def _reset_limiter():
    limiter.reset()
    yield


@pytest.fixture(autouse=True)
def outbox(monkeypatch):
    """Every test captures emails in memory; nothing can reach a real SMTP server by accident."""
    sender = email_sender.MemorySender()
    monkeypatch.setattr(email_sender, "get_sender", lambda: sender)
    return sender.sent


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


@pytest.fixture
def api(db):
    """TestClient whose requests use the rolled-back test session (commits become savepoints)."""
    def _get_db():
        try:
            yield db
        except Exception:
            db.rollback()
            raise
    app.dependency_overrides[get_db] = _get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
