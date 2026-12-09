from sqlalchemy import String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, engine
from app.models.base import IdMixin, TimestampMixin


def test_connection_and_isolation(db):
    assert db.execute(text("SELECT 1")).scalar_one() == 1
    assert db.execute(text("SELECT current_database()")).scalar_one() == "afriva_test_db"


def test_mixins_create_pk_and_timestamps(db):
    class Probe(Base, IdMixin, TimestampMixin):
        __tablename__ = "_probe_mixins"
        name: Mapped[str] = mapped_column(String(20))

    Probe.__table__.create(engine, checkfirst=True)
    try:
        row = Probe(name="a")
        db.add(row)
        db.commit()
        assert row.id is not None and row.created_at and row.updated_at
        first_updated = row.updated_at
        row.name = "b"
        db.commit()
        db.refresh(row)
        assert row.updated_at >= first_updated
    finally:
        db.rollback()
        Probe.__table__.drop(engine, checkfirst=True)
        Base.metadata.remove(Probe.__table__)
