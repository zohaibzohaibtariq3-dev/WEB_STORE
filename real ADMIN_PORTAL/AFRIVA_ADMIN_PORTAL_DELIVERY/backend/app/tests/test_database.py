from sqlalchemy import text


def test_connection_and_isolation(db):
    assert db.execute(text("SELECT 1")).scalar_one() == 1
    assert db.execute(text("SELECT current_database()")).scalar_one() == "afriva_test_db"
