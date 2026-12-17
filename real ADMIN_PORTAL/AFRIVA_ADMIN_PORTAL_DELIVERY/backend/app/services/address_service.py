from fastapi import HTTPException, status
from sqlalchemy import select, text, update
from sqlalchemy.orm import Session

from app.models.address import Address
from app.schemas.shopping import AddressIn, AddressUpdate

MAX_ADDRESSES = 10


def _country_exists(db: Session, country_id) -> bool:
    # Uses the Phase 3 `countries` table (needs an `id` column); never invents country ids.
    return db.execute(text("SELECT 1 FROM countries WHERE id = :cid"), {"cid": country_id}).first() is not None


def list_addresses(db: Session, user_id) -> list[Address]:
    return list(db.scalars(select(Address).where(Address.user_id == user_id)
                           .order_by(Address.is_default.desc(), Address.id.desc())))


def get_address(db: Session, user_id, address_id: int) -> Address:
    addr = db.scalar(select(Address).where(Address.id == address_id, Address.user_id == user_id))
    if addr is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Address not found")
    return addr


def _unset_defaults(db: Session, user_id, except_id: int | None = None) -> None:
    stmt = update(Address).where(Address.user_id == user_id, Address.is_default.is_(True))
    if except_id is not None:
        stmt = stmt.where(Address.id != except_id)
    db.execute(stmt.values(is_default=False))


def create_address(db: Session, user_id, data: AddressIn) -> Address:
    if not _country_exists(db, data.country_id):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "country_id does not exist")
    existing = list_addresses(db, user_id)
    if len(existing) >= MAX_ADDRESSES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"You can save at most {MAX_ADDRESSES} addresses")
    make_default = data.is_default or not existing
    if make_default:
        _unset_defaults(db, user_id)
    addr = Address(**{**data.model_dump(), "is_default": make_default}, user_id=user_id)
    db.add(addr)
    db.commit()
    db.refresh(addr)
    return addr


def update_address(db: Session, user_id, address_id: int, data: AddressUpdate) -> Address:
    addr = get_address(db, user_id, address_id)
    changes = data.model_dump(exclude_unset=True)
    if "country_id" in changes and not _country_exists(db, changes["country_id"]):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "country_id does not exist")
    if changes.get("is_default") is False and addr.is_default:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Choose another address as default instead")
    if changes.get("is_default") is True:
        _unset_defaults(db, user_id, except_id=addr.id)
    changes = {k: v for k, v in changes.items() if v is not None or k in ("company_name", "apartment")}
    for k, v in changes.items():
        setattr(addr, k, v)
    db.commit()
    db.refresh(addr)
    return addr


def set_default(db: Session, user_id, address_id: int) -> Address:
    addr = get_address(db, user_id, address_id)
    _unset_defaults(db, user_id, except_id=addr.id)
    addr.is_default = True
    db.commit()
    db.refresh(addr)
    return addr


def delete_address(db: Session, user_id, address_id: int) -> None:
    addr = get_address(db, user_id, address_id)
    was_default = addr.is_default
    db.delete(addr)
    db.flush()
    if was_default:
        nxt = db.scalar(select(Address).where(Address.user_id == user_id).order_by(Address.id.desc()))
        if nxt is not None:
            nxt.is_default = True
    db.commit()
