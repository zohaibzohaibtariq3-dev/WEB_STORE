# Afriva Backend — Phase 4: Categories, Brands, Products, Filtering

## Install (overlay on your Phase 3 project)
1. Unzip into your `backend/` folder (merge folders; no existing Phase 3 file is overwritten).
2. `pip install python-multipart` (needed for image uploads; add to requirements.txt)
3. Register models, in `app/models/__init__.py` add:

       from app.models.catalog import (Brand, Category, Product, ProductColor,
                                       ProductImage, ProductSize, ProductVariant)  # noqa: F401

4. In `app/main.py` add:

       from pathlib import Path
       from fastapi.staticfiles import StaticFiles
       from app.routers.catalog import router as catalog_router

       Path("uploads").mkdir(exist_ok=True)
       app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
       app.include_router(catalog_router, prefix="/api/v1")

5. Migration:

       alembic revision --autogenerate -m "phase 4 catalog"
       alembic upgrade head

   Check the generated file creates: categories, brands, product_colors, product_sizes, products,
   product_images, product_variants. If Phase 2 already created some of these, delete the duplicates
   from the new migration (or tell me and I'll match your Phase 2 models).

6. Run: `uvicorn app.main:app --reload`  then open http://localhost:8000/docs
7. Tests: `pytest app/tests/test_catalog.py -v`
   (uses in-memory SQLite by default; set `TEST_DATABASE_URL=postgresql+psycopg2://...` for a separate Postgres test DB)

## Assumptions about Phase 1-3 (adjust if different)
- `app.core.database` exposes `Base` (DeclarativeBase) and `get_db` (sync Session generator)
- `app.core.dependencies.get_current_user` returns the authenticated user
- Admin check lives in `app/core/permissions.py` (supports `is_admin`, `is_superuser`, or `role == "admin"`)

## Endpoints (all under /api/v1)
Public reads, admin-only writes.
- `categories`: GET list/search (`q`, `parent_id`, `root_only`), GET `/tree`, GET `/{id}`, GET `/slug/{slug}`, POST, PATCH, DELETE, POST `/{id}/image`
- `brands`: GET list/search/load-more (`q`, `featured`, `page`, `page_size`), GET `/{id}`, `/slug/{slug}`, POST, PATCH, DELETE, POST `/{id}/logo`
- `products`: GET list (filters: `q, category_id, category_slug, brand_id, min_price, max_price, color, size, dress_style, gender, in_stock, min_rating`; sort: `popular|newest|price_asc|price_desc|rating`; `page`, `page_size`)
  GET `/new-arrivals`, `/top-sellers`, `/featured`, `/dress-styles`, `/colors`, `/sizes`, `/slug/{slug}`, `/{id}`, `/{id}/related`, `/admin/list`
  POST, PATCH, DELETE; images: POST/DELETE `/{id}/images`, POST `/{id}/images/{img}/primary`; variants: POST/PATCH/DELETE `/{id}/variants`
  POST `/colors`, `/sizes` (admin)

## Behaviour notes
- Money is `Numeric(10,2)`; price filter/sort uses the effective price (discounted if set).
- A product with variants gets its `stock_quantity` from the sum of variants; color/size filters match variants that are in stock.
- Category filter includes all sub-categories. Categories/brands with products or children can't be deleted (409).
- Draft/archived products are hidden from public endpoints; admins use `/products/admin/list`.
- Images: JPEG/PNG/WebP only, content sniffed, 5 MB max (`MAX_UPLOAD_MB`), max 10 per product, stored in `uploads/` (`UPLOAD_DIR`).

## Not done / needs credentials
- Cloudinary is NOT implemented; images are stored locally. `app/utils/storage.py` is the single place to swap.
- `average_rating`, `total_reviews`, `sold_count` are columns only; Phase 8 (reviews) and Phase 6 (orders) will update them.
- Tested with SQLite and a stubbed Phase 3; not yet run against your real Postgres + Alembic.
