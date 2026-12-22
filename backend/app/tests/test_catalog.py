"""Phase 4 tests: categories, brands, products, filtering, images.

Self-contained: builds its own FastAPI app with only the catalog routers and overrides auth,
so it does not depend on Phase 3 test fixtures. Uses TEST_DATABASE_URL (a separate Postgres DB)
if set, otherwise in-memory SQLite.
"""
import io
import os
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.dependencies import get_current_user
from app.models import catalog as m
from app.routers.catalog import router as catalog_router
from app.utils.error_handlers import register_exception_handlers

TABLES = [m.Category.__table__, m.Brand.__table__, m.ProductColor.__table__, m.ProductSize.__table__,
          m.Product.__table__, m.ProductImage.__table__, m.ProductVariant.__table__]
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


@pytest.fixture()
def ctx(tmp_path, monkeypatch):
    from app.services import storage

    class FakeStorage:
        def save(self, data, folder, ext):
            public_id = f"afriva/{folder}/test-image"
            return SimpleNamespace(
                url=f"https://res.cloudinary.com/test/image/upload/v1/{public_id}{ext}",
                public_id=public_id,
            )

        def delete(self, public_id):
            return {"result": "ok"}

    monkeypatch.setattr(storage, "get_storage", lambda: FakeStorage())
    url = os.getenv("TEST_DATABASE_URL", "sqlite://")
    kwargs = {"connect_args": {"check_same_thread": False}, "poolclass": StaticPool} if url.startswith("sqlite") else {}
    engine = create_engine(url, **kwargs)
    Base.metadata.drop_all(engine, tables=TABLES)
    Base.metadata.create_all(engine, tables=TABLES)
    Session = sessionmaker(bind=engine, expire_on_commit=False)

    def _db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(catalog_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = _db
    state = SimpleNamespace(user=SimpleNamespace(is_admin=True))
    app.dependency_overrides[get_current_user] = lambda: state.user
    yield SimpleNamespace(client=TestClient(app), state=state)
    Base.metadata.drop_all(engine, tables=TABLES)


B = "/api/v1"


def seed(c):
    cat = c.post(f"{B}/categories", json={"name": "T-shirts"}).json()
    brand = c.post(f"{B}/brands", json={"name": "Afriva Basics"}).json()
    red = c.post(f"{B}/products/colors", json={"name": "Red", "hex_code": "#FF0000"}).json()
    blue = c.post(f"{B}/products/colors", json={"name": "Blue"}).json()
    s = c.post(f"{B}/products/sizes", json={"name": "S", "sort_order": 1}).json()
    l = c.post(f"{B}/products/sizes", json={"name": "L", "sort_order": 3}).json()
    return cat, brand, red, blue, s, l


def mk(c, cat, brand, **kw):
    body = {"name": "Basic Tee", "price": "30.00", "sku": "TEE-1", "category_id": cat["id"], "brand_id": brand["id"]}
    body.update(kw)
    return c.post(f"{B}/products", json=body)


def ok(r):
    assert r.status_code < 300, r.text
    return r


# ---------- authorization ----------
def test_non_admin_cannot_write(ctx):
    ctx.state.user = SimpleNamespace(is_admin=False)
    assert ctx.client.post(f"{B}/categories", json={"name": "X1"}).status_code == 403
    assert ctx.client.post(f"{B}/brands", json={"name": "X1"}).status_code == 403
    assert ctx.client.get(f"{B}/categories").status_code == 200  # reads stay public


# ---------- categories ----------
def test_category_crud_tree_and_guards(ctx):
    c = ctx.client
    parent = c.post(f"{B}/categories", json={"name": "Men Wear"}).json()
    assert parent["slug"] == "men-wear"
    child = c.post(f"{B}/categories", json={"name": "Jeans", "parent_id": parent["id"]}).json()
    assert c.post(f"{B}/categories", json={"name": "Men Wear"}).json()["slug"] == "men-wear-2"
    tree = c.get(f"{B}/categories/tree").json()
    assert tree[0]["children"][0]["id"] == child["id"]
    assert c.get(f"{B}/categories", params={"q": "jea"}).json()["total"] == 1
    # cycle prevention + delete guard
    assert c.patch(f"{B}/categories/{parent['id']}", json={"parent_id": child["id"]}).status_code == 400
    assert c.delete(f"{B}/categories/{parent['id']}").status_code == 409
    assert c.delete(f"{B}/categories/{child['id']}").status_code == 204
    assert c.get(f"{B}/categories/{child['id']}").status_code == 404
    assert c.post(f"{B}/categories", json={"name": "Bad", "parent_id": 999}).status_code == 404


# ---------- brands ----------
def test_brand_crud_pagination_and_duplicates(ctx):
    c = ctx.client
    for n in ["Alpha", "Beta", "Gamma"]:
        assert c.post(f"{B}/brands", json={"name": n}).status_code == 201
    assert c.post(f"{B}/brands", json={"name": "alpha"}).status_code == 409
    p1 = c.get(f"{B}/brands", params={"page": 1, "page_size": 2}).json()
    p2 = c.get(f"{B}/brands", params={"page": 2, "page_size": 2}).json()
    assert (len(p1["items"]), len(p2["items"]), p1["pages"]) == (2, 1, 2)
    assert c.get(f"{B}/brands", params={"q": "gam"}).json()["total"] == 1
    bid = p1["items"][0]["id"]
    assert c.patch(f"{B}/brands/{bid}", json={"is_featured": True}).json()["is_featured"] is True


# ---------- products ----------
def test_product_create_variants_stock_and_validation(ctx):
    c = ctx.client
    cat, brand, red, blue, s, l = seed(c)
    r = mk(c, cat, brand, discounted_price="24.00", variants=[
        {"color_id": red["id"], "size_id": s["id"], "stock_quantity": 5},
        {"color_id": blue["id"], "size_id": l["id"], "stock_quantity": 7}])
    assert r.status_code == 201, r.text
    p = r.json()
    assert p["stock_quantity"] == 12 and p["final_price"] == "24.00" and p["discount_percent"] == 20
    assert p["colors"] == ["Blue", "Red"] and p["sizes"] == ["S", "L"] and p["in_stock"] is True
    assert mk(c, cat, brand).status_code == 409                      # duplicate SKU
    assert mk(c, cat, brand, sku="X2", discounted_price="30.00").status_code == 422
    assert mk(c, cat, brand, sku="X3", price="-1").status_code == 422
    assert mk(c, cat, brand, sku="X4", category_id=999).status_code == 422
    dup = [{"color_id": red["id"], "size_id": s["id"]}] * 2
    assert mk(c, cat, brand, sku="X5", variants=dup).status_code == 422
    # stock managed by variants
    assert c.patch(f"{B}/products/{p['id']}", json={"stock_quantity": 99}).status_code == 400
    vid = p["variants"][0]["id"]
    after = c.patch(f"{B}/products/{p['id']}/variants/{vid}", json={"stock_quantity": 0}).json()
    assert after["stock_quantity"] == 7
    assert c.post(f"{B}/products/{p['id']}/variants",
                  json={"color_id": red["id"], "size_id": l["id"], "stock_quantity": 3}).json()["stock_quantity"] == 10
    assert c.post(f"{B}/products/{p['id']}/variants",
                  json={"color_id": red["id"], "size_id": l["id"]}).status_code == 409


def test_product_get_update_delete_and_draft_visibility(ctx):
    c = ctx.client
    cat, brand, *_ = seed(c)
    p = mk(c, cat, brand, name="Hoodie Pro", sku="H-1", stock_quantity=4).json()
    assert p["slug"] == "hoodie-pro"
    assert c.get(f"{B}/products/{p['id']}").json()["sku"] == "H-1"
    assert c.get(f"{B}/products/slug/hoodie-pro").status_code == 200
    up = c.patch(f"{B}/products/{p['id']}", json={"price": "40.00", "status": "draft"}).json()
    assert up["price"] == "40.00"
    assert c.get(f"{B}/products/{p['id']}").status_code == 404            # drafts hidden publicly
    assert c.get(f"{B}/products").json()["total"] == 0
    assert c.get(f"{B}/products/admin/list", params={"status": "draft"}).json()["total"] == 1
    assert c.patch(f"{B}/products/{p['id']}", json={"discounted_price": "99"}).status_code == 422
    assert c.delete(f"{B}/products/{p['id']}").status_code == 204
    assert c.get(f"{B}/products/{p['id']}").status_code == 404
    assert c.delete(f"{B}/products/{p['id']}").status_code == 404


def test_filtering_sorting_search_pagination(ctx):
    c = ctx.client
    cat, brand, red, blue, s, l = seed(c)
    sub = c.post(f"{B}/categories", json={"name": "Polo", "parent_id": cat["id"]}).json()
    other = c.post(f"{B}/brands", json={"name": "Other"}).json()
    mk(c, cat, brand, name="Cheap Red", sku="SKU-A", price="10.00", dress_style="Casual", gender="men",
       variants=[{"color_id": red["id"], "size_id": s["id"], "stock_quantity": 3}])
    mk(c, sub, other, name="Mid Blue Polo", sku="SKU-B", price="50.00", discounted_price="20.00", dress_style="Formal",
       variants=[{"color_id": blue["id"], "size_id": l["id"], "stock_quantity": 2}])
    mk(c, cat, brand, name="Pricey Sold Out", sku="SKU-C", price="90.00", stock_quantity=0)
    ids = {p["name"]: p["id"] for p in c.get(f"{B}/products", params={"page_size": 50}).json()["items"]}
    for name, rating, sold in [("Cheap Red", "4.50", 1), ("Mid Blue Polo", "3.00", 9), ("Pricey Sold Out", "5.00", 0)]:
        from app.core.database import get_db as g
        db = next(ctx.client.app.dependency_overrides[g]())
        pr = db.get(m.Product, ids[name]); pr.average_rating = rating; pr.sold_count = sold; db.commit(); db.close()

    def names(**params):
        return [p["name"] for p in c.get(f"{B}/products", params=params).json()["items"]]

    assert sorted(names(category_id=cat["id"])) == ["Cheap Red", "Mid Blue Polo", "Pricey Sold Out"]  # includes child
    assert names(category_id=sub["id"]) == ["Mid Blue Polo"]
    assert names(category_slug="polo") == ["Mid Blue Polo"]
    assert names(brand_id=other["id"]) == ["Mid Blue Polo"]
    assert names(min_price=15, max_price=60) == ["Mid Blue Polo"]            # effective (discounted) price
    assert names(color="red") == ["Cheap Red"] and names(size="l") == ["Mid Blue Polo"]
    assert names(color="red", size="L") == []
    assert names(dress_style="formal") == ["Mid Blue Polo"] and names(gender="men") == ["Cheap Red"]
    assert names(in_stock=False) == ["Pricey Sold Out"] and "Pricey Sold Out" not in names(in_stock=True)
    assert sorted(names(min_rating=4)) == ["Cheap Red", "Pricey Sold Out"]
    assert names(q="blue") == ["Mid Blue Polo"] and names(q="%") == []
    assert names(sort="price_asc") == ["Cheap Red", "Mid Blue Polo", "Pricey Sold Out"]
    assert names(sort="price_desc")[0] == "Pricey Sold Out"
    assert names(sort="popular")[0] == "Mid Blue Polo" and names(sort="rating")[0] == "Pricey Sold Out"
    assert c.get(f"{B}/products", params={"sort": "bogus"}).status_code == 422
    pg = c.get(f"{B}/products", params={"page": 2, "page_size": 2}).json()
    assert (pg["total"], len(pg["items"]), pg["pages"]) == (3, 1, 2)
    assert c.get(f"{B}/products/dress-styles").json() == ["Casual", "Formal"]


def test_homepage_style_lists_and_related(ctx):
    c = ctx.client
    cat, brand, *_ = seed(c)
    a = ok(mk(c, cat, brand, name="Tee A", sku="SKU-1", is_new_arrival=True, is_featured=True)).json()
    mk(c, cat, brand, name="Tee B", sku="SKU-2", is_top_selling=True)
    mk(c, cat, brand, name="Tee C", sku="SKU-3")
    assert [p["name"] for p in c.get(f"{B}/products/new-arrivals").json()] == ["Tee A"]
    assert [p["name"] for p in c.get(f"{B}/products/featured").json()] == ["Tee A"]
    assert [p["name"] for p in c.get(f"{B}/products/top-sellers").json()] == ["Tee B"]
    rel = c.get(f"{B}/products/{a['id']}/related").json()
    assert a["id"] not in [p["id"] for p in rel] and len(rel) == 2


# ---------- images ----------
def test_image_upload_validation_primary_and_removal(ctx):
    c = ctx.client
    cat, brand, *_ = seed(c)
    p = mk(c, cat, brand).json()
    url = f"{B}/products/{p['id']}/images"
    r = c.post(url, files=[("files", ("a.png", io.BytesIO(PNG), "image/png")),
                           ("files", ("b.png", io.BytesIO(PNG), "image/png"))])
    assert r.status_code == 201, r.text
    imgs = r.json()["images"]
    assert [i["is_primary"] for i in imgs] == [True, False]
    assert c.post(url, files=[("files", ("x.txt", io.BytesIO(b"hi"), "text/plain"))]).status_code == 415
    assert c.post(url, files=[("files", ("fake.png", io.BytesIO(b"not an image"), "image/png"))]).status_code == 415
    big = io.BytesIO(PNG + b"\x00" * (5 * 1024 * 1024 + 1))
    assert c.post(url, files=[("files", ("big.png", big, "image/png"))]).status_code == 413
    swapped = c.post(f"{url}/{imgs[1]['id']}/primary").json()["images"]
    assert [i["is_primary"] for i in swapped] == [False, True]
    left = c.delete(f"{url}/{imgs[1]['id']}").json()["images"]
    assert len(left) == 1 and left[0]["is_primary"] is True
    assert c.delete(f"{url}/9999").status_code == 404
    assert c.get(f"{B}/products/{p['id']}").json()["images"][0]["url"].startswith("https://res.cloudinary.com/test/")
