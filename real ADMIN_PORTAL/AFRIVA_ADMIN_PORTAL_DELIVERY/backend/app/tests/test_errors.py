from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.main import create_app
from app.utils.exceptions import ConflictError


def _app_with_probe_routes() -> FastAPI:
    app = create_app()

    class Body(BaseModel):
        qty: int

    @app.get("/_probe/conflict")
    def conflict():
        raise ConflictError("Email already registered", details={"field": "email"})

    @app.get("/_probe/boom")
    def boom():
        raise RuntimeError("secret internal detail")

    @app.post("/_probe/validate")
    def validate(body: Body):
        return body

    return app


def test_app_error_envelope():
    r = TestClient(_app_with_probe_routes()).get("/_probe/conflict")
    assert r.status_code == 409
    err = r.json()["error"]
    assert r.json()["success"] is False
    assert err["code"] == "conflict" and err["details"] == {"field": "email"}
    assert err["request_id"] == r.headers["X-Request-ID"]


def test_404_uses_envelope(client):
    r = client.get("/api/v1/nope")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"


def test_validation_error_envelope():
    r = TestClient(_app_with_probe_routes()).post("/_probe/validate", json={"qty": "abc"})
    assert r.status_code == 422
    assert r.json()["error"]["details"][0]["field"] == "qty"


def test_unhandled_error_hides_internals(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "DEBUG", False)
    c = TestClient(_app_with_probe_routes(), raise_server_exceptions=False)
    r = c.get("/_probe/boom")
    assert r.status_code == 500
    assert "secret internal detail" not in r.text
    assert r.json()["error"]["code"] == "internal_error"
