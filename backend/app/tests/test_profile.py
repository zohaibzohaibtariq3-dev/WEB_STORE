from pathlib import Path

from sqlalchemy import select

from app.core.config import settings
from app.models import Address, Cart, User
from app.tests.factories import make_address, make_order
from app.tests.helpers import (PASSWORD, bearer, code_from, country, login, logged_in, phone_for,
                               reg_payload, register)

U = "/api/v1/users"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


def _row(db, email):
    return db.scalar(select(User).where(User.email == email))


# ------------------------------------------------------------ profile
def test_get_and_update_profile(api, db, outbox):
    payload, t = logged_in(api, db, outbox)
    h = bearer(t)
    assert api.get(f"{U}/me", headers=h).json()["username"] == payload["username"]
    r = api.patch(f"{U}/me", headers=h, json={"first_name": "Amina", "last_name": "Khan", "brand_name": "Amina Wear",
                                              "username": "amina.k", "phone_number": phone_for("PK")})
    body = r.json()
    assert r.status_code == 200 and (body["first_name"], body["username"], body["brand_name"]) == ("Amina", "amina.k", "Amina Wear")
    assert api.patch(f"{U}/me", headers=h, json={"username": "amina.k"}).status_code == 200  # own name is fine


def test_profile_update_rules(api, db, outbox):
    p1, t1 = logged_in(api, db, outbox)
    p2, _ = logged_in(api, db, outbox)
    h = bearer(t1)
    r = api.patch(f"{U}/me", headers=h, json={"username": p2["username"].upper()})
    assert r.status_code == 409 and r.json()["error"]["code"] == "username_taken"
    assert api.patch(f"{U}/me", headers=h, json={"phone_number": "12"}).status_code == 422
    assert api.patch(f"{U}/me", headers=h, json={"country_id": 99999999}).status_code == 422
    assert api.patch(f"{U}/me", headers=h, json={"email": "x@example.com"}).status_code == 422  # not editable here
    assert api.patch(f"{U}/me", headers=h, json={"role": "admin"}).status_code == 422  # no privilege escalation
    assert api.patch(f"{U}/me", json={"first_name": "x"}).status_code == 401


def test_country_change_revalidates_phone(api, db, outbox):
    _, t = logged_in(api, db, outbox)
    h = bearer(t)
    us = country(db, "US")
    r = api.patch(f"{U}/me", headers=h, json={"country_id": us.id})  # existing PK phone no longer fits
    assert r.status_code == 422 and r.json()["error"]["details"][0]["field"] == "phone_number"
    ok = api.patch(f"{U}/me", headers=h, json={"country_id": us.id, "phone_number": phone_for("US")})
    assert ok.status_code == 200 and ok.json()["country_id"] == us.id


# ------------------------------------------------------------ email change
def test_email_change_flow(api, db, outbox):
    payload, t = logged_in(api, db, outbox)
    h = bearer(t)
    new = "new.address@example.com"
    assert api.post(f"{U}/me/email-change", headers=h, json={"new_email": new, "password": "Wrong1Pass"}).status_code == 401
    other, _ = logged_in(api, db, outbox)
    assert api.post(f"{U}/me/email-change", headers=h, json={"new_email": other["email"], "password": PASSWORD}).status_code == 409
    assert api.post(f"{U}/me/email-change", headers=h, json={"new_email": payload["email"], "password": PASSWORD}).status_code == 422

    outbox.clear()
    assert api.post(f"{U}/me/email-change", headers=h, json={"new_email": new, "password": PASSWORD}).status_code == 200
    assert outbox[0].to == new  # code goes to the NEW address
    code = code_from(outbox[0])
    assert api.post(f"{U}/me/email-change/confirm", headers=h, json={"code": "000000" if code != "000000" else "111111"}).status_code == 400
    r = api.post(f"{U}/me/email-change/confirm", headers=h, json={"code": code})
    assert r.status_code == 200 and r.json()["email"] == new
    assert login(api, new).status_code == 200 and login(api, payload["email"]).status_code == 401
    assert outbox[-1].to == payload["email"] and new in outbox[-1].text  # old address is warned


# ------------------------------------------------------------ password
def test_change_password(api, db, outbox):
    payload, t1 = logged_in(api, db, outbox)
    t2 = login(api, payload["email"]).json()  # second device
    h = bearer(t1)
    new = "Fresh8Password"
    body = lambda cur, n, c=None: {"current_password": cur, "new_password": n, "confirm_password": c or n}  # noqa: E731
    assert api.post(f"{U}/me/change-password", headers=h, json=body("Wrong1Pass", new)).status_code == 401
    assert api.post(f"{U}/me/change-password", headers=h, json=body(PASSWORD, new, "mismatch1A")).status_code == 422
    assert api.post(f"{U}/me/change-password", headers=h, json=body(PASSWORD, PASSWORD)).status_code == 422
    assert api.post(f"{U}/me/change-password", headers=h, json=body(PASSWORD, "weak")).status_code == 422
    assert api.post(f"{U}/me/change-password", headers=h, json=body(PASSWORD, new)).status_code == 200
    assert api.get(f"{U}/me", headers=h).status_code == 200            # this device stays signed in
    assert api.get(f"{U}/me", headers=bearer(t2)).status_code == 401   # other devices are signed out
    assert login(api, payload["email"], PASSWORD).status_code == 401 and login(api, payload["email"], new).status_code == 200
    assert "password was just changed" in outbox[-1].text


# ------------------------------------------------------------ sessions
def test_sessions_list(api, db, outbox):
    payload, t = logged_in(api, db, outbox)
    login(api, payload["email"])
    sessions = api.get(f"{U}/me/sessions", headers=bearer(t)).json()
    assert len(sessions) == 2 and {"id", "user_agent", "ip_address", "created_at", "expires_at"} == set(sessions[0])
    assert api.post(f"{U}/me/logout-all", headers=bearer(t)).status_code == 200
    assert api.get(f"{U}/me", headers=bearer(t)).status_code == 401


# ------------------------------------------------------------ profile picture
def test_profile_picture_lifecycle(api, db, outbox, tmp_path, monkeypatch):
    from app.services import user_service
    from app.services.storage import LocalStorage
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    local_storage = LocalStorage()
    monkeypatch.setattr(user_service, "get_storage", lambda: local_storage)
    monkeypatch.setattr(
        user_service,
        "safe_delete",
        lambda public_id, url=None: local_storage.delete(public_id) if public_id else None,
    )
    _, t = logged_in(api, db, outbox)
    h = bearer(t)
    r = api.post(f"{U}/me/profile-picture", headers=h, files={"file": ("me.png", PNG, "image/png")})
    assert r.status_code == 200
    url = r.json()["profile_picture_url"]
    first = tmp_path / url.split("/uploads/")[1]
    assert url.endswith(".png") and first.is_file()
    r2 = api.post(f"{U}/me/profile-picture", headers=h, files={"file": ("x.jpg", b"\xff\xd8\xff" + b"0" * 50, "image/jpeg")})
    assert r2.status_code == 200 and not first.exists()  # replaced file is removed
    second = tmp_path / r2.json()["profile_picture_url"].split("/uploads/")[1]
    assert second.is_file()
    r3 = api.delete(f"{U}/me/profile-picture", headers=h)
    assert r3.json()["profile_picture_url"] is None and not second.exists()


def test_profile_picture_rejects_bad_uploads(api, db, outbox, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_MB", 1)
    _, t = logged_in(api, db, outbox)
    h = bearer(t)
    fake = api.post(f"{U}/me/profile-picture", headers=h, files={"file": ("evil.png", b"<?php echo 1;", "image/png")})
    assert fake.status_code == 415                                  # content-type header is not trusted
    svg = api.post(f"{U}/me/profile-picture", headers=h, files={"file": ("a.svg", b"<svg onload=alert(1)>", "image/svg+xml")})
    assert svg.status_code == 415
    big = api.post(f"{U}/me/profile-picture", headers=h, files={"file": ("big.png", PNG + b"0" * (1024 * 1024), "image/png")})
    assert big.status_code == 413 and big.json()["error"]["code"] == "payload_too_large"
    assert api.post(f"{U}/me/profile-picture", headers=h, files={"file": ("e.png", b"", "image/png")}).status_code == 422
    assert api.post(f"{U}/me/profile-picture", files={"file": ("me.png", PNG, "image/png")}).status_code == 401
    assert list(Path(tmp_path).rglob("*.*")) == []                  # nothing was written


def test_uploaded_files_are_served_statically(api):
    from app.services.storage import LocalStorage
    stored = LocalStorage().save(PNG, "test-static", ".png")
    try:
        r = api.get("/uploads/" + stored.public_id)
        assert r.status_code == 200 and r.content == PNG and r.headers["x-content-type-options"] == "nosniff"
        assert api.get("/uploads/../.env").status_code in (400, 404)
    finally:
        LocalStorage().delete(stored.public_id)


# ------------------------------------------------------------ delete account
def test_delete_account(api, db, outbox):
    payload, t = logged_in(api, db, outbox)
    user = _row(db, payload["email"])
    uid = user.id
    make_address(db, user, country(db))
    db.add(Cart(user_id=uid)); db.flush()
    order = make_order(db, user=user)
    db.commit()  # real data must be committed: a failed request rolls back anything uncommitted
    assert db.scalar(select(Address).where(Address.user_id == uid)) and db.scalar(select(Cart).where(Cart.user_id == uid))
    h = bearer(t)
    assert api.request("DELETE", f"{U}/me", headers=h, json={"password": "Wrong1Pass"}).status_code == 401
    r = api.request("DELETE", f"{U}/me", headers=h, json={"password": PASSWORD})
    assert r.status_code == 200
    assert api.get(f"{U}/me", headers=h).status_code == 401
    assert login(api, payload["email"]).status_code == 401
    db.expire_all()
    gone = db.get(User, uid)
    assert gone.deleted_at and not gone.is_active and payload["email"] not in gone.email
    assert gone.first_name is None and gone.phone_number is None and gone.username == f"deleted_{uid}"
    assert db.scalar(select(Address).where(Address.user_id == uid)) is None
    assert db.scalar(select(Cart).where(Cart.user_id == uid)) is None
    assert order.id and db.get(type(order), order.id).user_id == uid  # order history retained
    # the e-mail address and username can be used again
    _, again = register(api, db, email=payload["email"], username=payload["username"])
    assert again.status_code == 201
