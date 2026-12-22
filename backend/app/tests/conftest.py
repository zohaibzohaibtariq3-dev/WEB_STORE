import os
from pathlib import Path

# Must happen BEFORE the app is imported so tests can never hit the dev database.
os.environ["ENVIRONMENT"] = "testing"
os.environ["RATE_LIMIT_ENABLED"] = "false"  # rate-limit tests switch it on explicitly
if os.environ.get("AFRIVA_TEST_POSTGRES") != "1":
    # Safe default: never connect to PostgreSQL just because .env defines a test URL.
    os.environ["ALLOW_SQLITE"] = "true"
    os.environ["TEST_DATABASE_URL"] = "sqlite://"
if os.environ.get("AFRIVA_TEST_CLOUDINARY") != "1":
    # Tests must never upload to the configured production Cloudinary account.
    for _key in ("CLOUDINARY_CLOUD_NAME", "CLOUDINARY_API_KEY", "CLOUDINARY_API_SECRET"):
        os.environ[_key] = ""

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import inspect, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.database import engine, get_db  # noqa: E402
from app.emails import sender as email_sender  # noqa: E402
from app.models import Base, Role  # noqa: E402
from app.main import app  # noqa: E402
from app.middleware.rate_limit import limiter  # noqa: E402
from app.services.country_service import load_countries  # noqa: E402

assert settings.ENVIRONMENT == "testing"
if engine.dialect.name == "sqlite":
    # SQLite is the safest default for the test suite: `sqlite://` is an
    # isolated in-memory database and never connects to either PostgreSQL DB.
    assert settings.ALLOW_SQLITE and engine.url.database in (None, ":memory:"), (
        "SQLite tests must use an explicitly enabled in-memory database"
    )
else:
    assert os.environ.get("AFRIVA_TEST_POSTGRES") == "1", "PostgreSQL tests require explicit opt-in"
    assert engine.url.database and "test" in engine.url.database.lower(), (
        f"Refusing to run tests against non-isolated database: {engine.url.database}"
    )
    assert engine.url.database != make_url(settings.DATABASE_URL).database, (
        "Refusing to run tests against the configured development database"
    )


@pytest.fixture(scope="session", autouse=True)
def migrated_database(request):
    """Build only in-memory SQLite; never reset or migrate a PostgreSQL database."""
    cfg = Config("alembic.ini")
    if engine.dialect.name != "sqlite" and request.session.items and all(
        Path(item.path).name == "test_catalog.py" for item in request.session.items
    ):
        # test_catalog owns a narrower schema and manages it in its own fixture.
        # Leave the newly created, isolated schema empty for that fixture.
        yield cfg
        return
    if engine.dialect.name == "sqlite":
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
        with Session(engine) as s:
            for name in ("customer", "admin"):
                if not s.query(Role).filter_by(name=name).first():
                    s.add(Role(name=name))
            s.commit()
    else:
        expected_schema = os.environ.get("AFRIVA_TEST_SCHEMA")
        with engine.connect() as connection:
            active_schema = connection.execute(text("SELECT current_schema()")).scalar_one()
        if not expected_schema or active_schema != expected_schema or active_schema == "public":
            raise RuntimeError(
                "PostgreSQL tests require the explicitly approved, non-public AFRIVA_TEST_SCHEMA "
                "to match the connection search_path."
            )
        app_tables = set(inspect(engine).get_table_names()) - {"alembic_version"}
        if app_tables:
            raise RuntimeError(
                f"Refusing to initialize a non-empty PostgreSQL test schema: {sorted(app_tables)}"
            )
        # The approved runner supplies a unique schema in afriva_test_db and
        # scopes the connection search_path to it before this fixture runs.
        # This creates tables only in that verified schema; it never runs Alembic.
        Base.metadata.create_all(engine)
        with Session(engine) as s:
            for name in ("customer", "admin"):
                if not s.query(Role).filter_by(name=name).first():
                    s.add(Role(name=name))
            s.commit()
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
