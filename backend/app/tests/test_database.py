from sqlalchemy import text


def test_connection_and_isolation(db):
    assert db.execute(text("SELECT 1")).scalar_one() == 1
    from app.core.database import engine
    if engine.dialect.name == "sqlite":
        assert engine.url.database is None
    else:
        assert db.execute(text("SELECT current_database()")).scalar_one() == engine.url.database
