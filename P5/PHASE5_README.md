# Afriva Backend — Phase 5: Cart, Wishlist, Addresses, Promo Codes

Requires Phase 4 (catalog) to be installed first: Phase 5 imports `app.models.catalog`, `app.schemas.catalog`
and `app.core.permissions`.

## Install (overlay on your project)
1. Unzip into `backend/` (merge folders; nothing from Phases 1-4 is overwritten).
2. `app/models/__init__.py` — add:

       from app.models.promo import PromoCode, PromoCodeUsage      # noqa: F401
       from app.models.cart import Cart, CartItem, Wishlist, WishlistItem  # noqa: F401
       from app.models.address import Address                      # noqa: F401

3. `app/main.py` — add:

       from app.routers.shopping import router as shopping_router
       app.include_router(shopping_router, prefix="/api/v1")

4. Migration:

       alembic revision --autogenerate -m "phase 5 cart wishlist addresses promo"
       alembic upgrade head

   Creates: promo_codes, promo_code_usages, carts, cart_items, wishlists, wishlist_items, addresses.
   Check that `cart_items` gets the partial unique index `uq_cart_item_no_variant` (WHERE variant_id IS NULL);
   Alembic sometimes omits `postgresql_where` — if so, add it to the migration by hand.
5. Optional env vars (defaults shown): `DELIVERY_FEE=15.00`, `FREE_DELIVERY_THRESHOLD=200.00`, `MAX_CART_QTY_PER_ITEM=10`
6. Tests: `pytest app/tests/test_shopping.py -v`
   (in-memory SQLite by default; `TEST_DATABASE_URL=postgresql+psycopg2://...` uses a separate Postgres DB)

## Assumptions about your Phase 2-3 tables
- `users.id` and `countries.id` exist. `user_id` / `country_id` column types are taken from those tables (int or UUID).
- `get_current_user` returns an object with `.id`.
- Country validation runs `SELECT 1 FROM countries WHERE id = :id` (needs the `countries` table with an `id` column).

## Endpoints (/api/v1, all require login)
- **cart**: GET `/cart`, POST `/cart/items`, PATCH/DELETE `/cart/items/{id}`, DELETE `/cart`, POST/DELETE `/cart/promo`
- **wishlist**: GET `/wishlist`, POST `/wishlist/items`, GET `/wishlist/check/{product_id}`,
  POST `/wishlist/items/{product_id}/move-to-cart`, DELETE `/wishlist/items/{product_id}`, DELETE `/wishlist`
- **addresses**: GET/POST `/addresses`, GET/PATCH/DELETE `/addresses/{id}`, POST `/addresses/{id}/default`
- **promo-codes**: POST `/promo-codes/validate` (users); admin: GET/POST `/promo-codes`, GET/PATCH/DELETE `/promo-codes/{id}`

## Behaviour notes
- Prices are never stored in the cart or accepted from the client; every GET recalculates from current product prices.
- Totals: `subtotal` (regular prices) − `product_discount` (sale prices) − `promo_discount` + `delivery_fee` = `total`.
  Promo codes apply to the amount after sale prices. Delivery is free at/above the threshold (Phase 7 replaces this with shipping methods).
- Stock is checked on add/update (variant stock when the product has variants). If stock changes later, `GET /cart`
  flags the line (`issue`, `has_issues`) — Phase 6 checkout must re-validate stock inside its transaction.
- Cart promo stays attached; if it stops being valid (expired, minimum no longer met) `promo.valid=false`, discount is 0 with a message.
- Promo usage is NOT consumed when applied to a cart. Phase 6 must call `promo_service.record_usage(db, promo, user_id, order_id, discount)`
  inside the order transaction (atomic global limit check; per-user limit is checked by `promo_service.check`).
  `promo_code_usages.order_id` has no FK yet; add it in Phase 6.
- Addresses: first address is default automatically; max 10 per user; deleting the default promotes the newest remaining one.
  Orders (Phase 6) must copy the address into a snapshot.
- Wishlist add is idempotent; move-to-cart is atomic (a failed move keeps the wishlist item).

## Not covered yet
- Shipping methods/fees by country (Phase 7), checkout/order creation (Phase 6), rate limiting.
- Tested on SQLite with stubbed Phase 1-3 tables; Postgres DDL compiles but the migration hasn't run against your real database.
