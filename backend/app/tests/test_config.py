import pytest
from pydantic import ValidationError

from app.core.config import Settings

DB = "postgresql://u:p@localhost/db"
GOOD_KEY = "k" * 64


def make(**kw):
    defaults = {"ALLOW_SQLITE": False, "TEST_DATABASE_URL": None}
    defaults.update(kw)
    return Settings(_env_file=None, DATABASE_URL=DB, SECRET_KEY=GOOD_KEY, **defaults)


def test_url_normalized_to_psycopg():
    assert make().DATABASE_URL.startswith("postgresql+psycopg://")


def test_short_secret_rejected():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, DATABASE_URL=DB, SECRET_KEY="short")


def test_production_rejects_insecure_secret_and_debug():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, DATABASE_URL=DB, ENVIRONMENT="production",
                 SECRET_KEY="change-me-" + "x" * 40)
    with pytest.raises(ValidationError):
        make(ENVIRONMENT="production", DEBUG=True)


def test_non_postgres_url_rejected():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, DATABASE_URL="sqlite:///x.db", SECRET_KEY=GOOD_KEY, ALLOW_SQLITE=False)


def test_testing_env_requires_and_uses_test_db():
    with pytest.raises(RuntimeError):
        make(ENVIRONMENT="testing").effective_database_url
    s = make(ENVIRONMENT="testing", TEST_DATABASE_URL="postgresql://u:p@localhost/t_test")
    assert s.effective_database_url.endswith("/t_test")


def test_cors_origins_parsing():
    assert make(CORS_ORIGINS="http://a.com, http://b.com").cors_origins_list == [
        "http://a.com", "http://b.com"]
