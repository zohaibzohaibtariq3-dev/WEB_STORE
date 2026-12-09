"""Admin view of the Phase 3 `users` table.

I could not see your Phase 3 user model, so this adapter inspects the `users` table (via Base.metadata) and works with
whichever of these columns exist. It never selects or returns password hashes or tokens. If your column names differ,
edit CANDIDATES below. Role changes support: a `role` column (string/enum), `is_admin` / `is_superuser` booleans, or a
`role_id` pointing at a `roles` table with a `name` column.
"""
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import String, cast, func, not_, or_, select, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.core.database import Base
from app.models.engagement import Review
from app.models.order import Order
from app.models.returns import ReturnRequest

CANDIDATES = {
    "email": ["email"], "username": ["username", "user_name"], "first_name": ["first_name", "firstname"],
    "last_name": ["last_name", "lastname"], "phone": ["phone", "phone_number"],
    "account_type": ["account_type"], "brand_name": ["brand_name"],
    "is_active": ["is_active", "active"], "is_verified": ["is_verified", "is_email_verified", "email_verified", "verified"],
    "created_at": ["created_at", "date_joined"], "last_login": ["last_login", "last_login_at"],
    "role": ["role"], "role_id": ["role_id"], "is_admin": ["is_admin"], "is_superuser": ["is_superuser"],
}
OUTPUT_FIELDS = ["email", "username", "first_name", "last_name", "phone", "account_type", "brand_name", "is_active",
                 "is_verified", "created_at", "last_login"]
COUNTED_STATUSES = ("confirmed", "processing", "shipped", "delivered")


def users_table():
    table = Base.metadata.tables.get("users")
    if table is None:
        raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "No `users` table is registered in the SQLAlchemy metadata")
    return table


def roles_table():
    return Base.metadata.tables.get("roles")


def _cols(table) -> dict:
    return {k: next((table.c[n] for n in names if n in table.c), None) for k, names in CANDIDATES.items()}


def coerce_id(table, raw):
    try:
        py = table.c.id.type.python_type
    except NotImplementedError:
        py = str
    try:
        return int(raw) if py is int else (UUID(str(raw)) if py is UUID else str(raw))
    except (ValueError, TypeError):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")


def _role_lookup(db: Session) -> dict:
    roles = roles_table()
    if roles is None or "name" not in roles.c:
        return {}
    return {r[0]: str(r[1]).lower() for r in db.execute(select(roles.c.id, roles.c.name))}


def _admin_condition(db: Session, c: dict):
    if c["role"] is not None:
        return func.lower(cast(c["role"], String)) == "admin"
    for k in ("is_admin", "is_superuser"):
        if c[k] is not None:
            return c[k].is_(True)
    if c["role_id"] is not None:
        roles = roles_table()
        if roles is not None and "name" in roles.c:
            return c["role_id"].in_(select(roles.c.id).where(func.lower(roles.c.name) == "admin"))
    return None


def _row_to_dict(row, table, c: dict, roles: dict) -> dict:
    m = row._mapping
    out = {"id": m[table.c.id]}
    for f in OUTPUT_FIELDS:
        out[f] = m[c[f]] if c[f] is not None else None
    role = None
    if c["role"] is not None:
        v = m[c["role"]]
        role = str(getattr(v, "value", v)).lower() if v is not None else "customer"
    else:
        flags = [m[c[k]] for k in ("is_admin", "is_superuser") if c[k] is not None]
        if flags:
            role = "admin" if any(bool(f) for f in flags) else "customer"
        elif c["role_id"] is not None:
            role = roles.get(m[c["role_id"]])
    out["role"] = role
    return out


def _select_columns(table, c: dict):
    cols = [table.c.id] + [c[f] for f in OUTPUT_FIELDS if c[f] is not None]
    for k in ("role", "role_id", "is_admin", "is_superuser"):
        if c[k] is not None:
            cols.append(c[k])
    return cols


def list_users(db: Session, q: str | None, is_active: bool | None, role: str | None, page: int, page_size: int):
    table = users_table()
    c = _cols(table)
    conds = []
    if q:
        like = f"%{q.strip()}%"
        parts = [c[k].ilike(like) for k in ("email", "username", "first_name", "last_name") if c[k] is not None]
        if parts:
            conds.append(or_(*parts))
    if is_active is not None:
        if c["is_active"] is None:
            raise HTTPException(status.HTTP_409_CONFLICT, "Your users table has no is_active column to filter on")
        conds.append(c["is_active"].is_(is_active))
    if role:
        cond = _admin_condition(db, c)
        if cond is None:
            raise HTTPException(status.HTTP_409_CONFLICT, "Could not detect how roles are stored on your users table")
        conds.append(cond if role == "admin" else not_(cond))
    total = db.scalar(select(func.count()).select_from(table).where(*conds)) or 0
    rows = db.execute(select(*_select_columns(table, c)).where(*conds).order_by(table.c.id.desc())
                      .offset((page - 1) * page_size).limit(page_size)).all()
    roles = _role_lookup(db)
    return [_row_to_dict(r, table, c, roles) for r in rows], total


def get_user(db: Session, raw_id) -> dict:
    table = users_table()
    c = _cols(table)
    uid = coerce_id(table, raw_id)
    row = db.execute(select(*_select_columns(table, c)).where(table.c.id == uid)).first()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return _row_to_dict(row, table, c, _role_lookup(db))


def get_many(db: Session, ids: list) -> dict:
    """{id: {"id","email","name"}} for the order list; empty when the table can't be read."""
    try:
        table = users_table()
        c = _cols(table)
        cols = [table.c.id] + [c[k] for k in ("email", "first_name", "last_name", "username") if c[k] is not None]
        rows = db.execute(select(*cols).where(table.c.id.in_(list(set(ids))))).all()
    except Exception:  # noqa: BLE001 - dashboard must still load without customer names
        return {}
    out = {}
    for r in rows:
        m = r._mapping
        first = m[c["first_name"]] if c["first_name"] is not None else None
        last = m[c["last_name"]] if c["last_name"] is not None else None
        name = " ".join(p for p in (first, last) if p) or (m[c["username"]] if c["username"] is not None else None)
        out[m[table.c.id]] = {"id": m[table.c.id], "email": m[c["email"]] if c["email"] is not None else None, "name": name}
    return out


def count_users(db: Session) -> int:
    try:
        return int(db.scalar(select(func.count()).select_from(users_table())) or 0)
    except HTTPException:
        return 0


def user_stats(db: Session, uid) -> dict:
    spent = db.scalar(select(func.coalesce(func.sum(Order.total), 0)).where(Order.user_id == uid,
                                                                           Order.status.in_(COUNTED_STATUSES)))
    return {"orders": db.scalar(select(func.count(Order.id)).where(Order.user_id == uid)) or 0,
            "total_spent": Decimal(str(spent or 0)).quantize(Decimal("0.01")),
            "last_order_at": db.scalar(select(func.max(Order.created_at)).where(Order.user_id == uid)),
            "reviews": db.scalar(select(func.count(Review.id)).where(Review.user_id == uid)) or 0,
            "returns": db.scalar(select(func.count(ReturnRequest.id)).where(ReturnRequest.user_id == uid)) or 0}


def user_detail(db: Session, raw_id) -> dict:
    user = get_user(db, raw_id)
    return {**user, "stats": user_stats(db, user["id"])}


def set_active(db: Session, raw_id, active: bool) -> dict:
    table = users_table()
    c = _cols(table)
    if c["is_active"] is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Your users table has no is_active column")
    user = get_user(db, raw_id)
    db.execute(update(table).where(table.c.id == user["id"]).values({c["is_active"].key: active}))
    db.commit()
    return get_user(db, raw_id)


def set_role(db: Session, raw_id, role: str) -> dict:
    table = users_table()
    c = _cols(table)
    user = get_user(db, raw_id)
    if c["role"] is not None:
        values = {c["role"].key: role}
    elif c["is_admin"] is not None or c["is_superuser"] is not None:
        col = c["is_admin"] if c["is_admin"] is not None else c["is_superuser"]
        values = {col.key: role == "admin"}
    elif c["role_id"] is not None and roles_table() is not None and "name" in roles_table().c:
        roles = roles_table()
        role_id = db.scalar(select(roles.c.id).where(func.lower(roles.c.name) == role))
        if role_id is None:
            raise HTTPException(status.HTTP_409_CONFLICT, f"Role '{role}' does not exist in your roles table")
        values = {c["role_id"].key: role_id}
    else:
        raise HTTPException(status.HTTP_409_CONFLICT, "Could not detect how roles are stored on your users table")
    try:
        db.execute(update(table).where(table.c.id == user["id"]).values(values))
        db.commit()
    except DBAPIError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, f"Your users table does not accept the role value '{role}'")
    return get_user(db, raw_id)
