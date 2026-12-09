# Afriva Backend — Phase 7: Delivery, Tracking, Returns, Refunds

Requires Phases 4-6. **This phase replaces 5 files and 2 test files from Phases 5/6** (listed below) so that
delivery fees come from shipping methods instead of environment variables.

## Install
1. Unzip into `backend/` and **allow overwrite** of these files (they are the Phase 5/6 versions plus small changes):

       app/services/pricing.py            (finalize() accepts a fee function)
       app/services/cart_service.py       (cart delivery fee = default shipping method)
       app/services/checkout_service.py   (shipping method selection + shipment creation)
       app/schemas/orders.py              (PlaceOrderIn.shipping_method, summary shipping_methods)
       app/routers/checkout.py            (summary accepts ?shipping_method=)
       app/tests/test_shopping.py         (test DB now also creates shipping tables)
       app/tests/test_orders_payments.py  (same)

   If you edited any of the first five yourself, merge instead of overwriting; the changes are small.
2. `app/models/__init__.py` — add:

       from app.models.shipping import Shipment, ShipmentTracking, ShippingMethod          # noqa: F401
       from app.models.returns import ReturnImage, ReturnItem, ReturnRequest               # noqa: F401

3. `app/main.py` — add:

       from app.routers.logistics import router as logistics_router
       app.include_router(logistics_router, prefix="/api/v1")

4. Migration (run it right away — the cart now reads `shipping_methods`):

       alembic revision --autogenerate -m "phase 7 shipping returns"
       alembic upgrade head

   Creates: shipping_methods, shipments, shipment_tracking, return_requests, return_items, return_images.
5. Optional env vars: `RETURN_WINDOW_DAYS=14`, `COURIER_TRACKING_URL_TEMPLATE=https://track.example.com/{tracking_number}`,
   `COURIER_TRACKING_URLS={"TCS":"https://.../{tracking_number}"}`. (`DELIVERY_FEE` / `FREE_DELIVERY_THRESHOLD` are now only the
   fallback "Standard Delivery" used while no shipping method exists in the database.)
6. Tests: `pytest app/tests -v` (SQLite by default; `TEST_DATABASE_URL=postgresql+psycopg2://...` for a separate Postgres DB)

## Endpoints (/api/v1)
- **Shipping methods**: GET `/shipments/methods` (public), admin: GET `/shipments/methods/admin`, POST `/shipments/methods`,
  PATCH/DELETE `/shipments/methods/{id}`
- **Checkout**: `GET /checkout/summary?shipping_method=` now lists `shipping_methods` with the fee for the current cart;
  `POST /checkout/place-order` accepts `shipping_method`.
- **Delivery & tracking**: GET `/shipments/order/{order_id}` (my delivery details + tracking history), GET `/shipments/track/{tracking_number}`;
  admin: GET/PATCH `/shipments/admin/order/{order_id}` (courier, tracking number, ETA), POST `/shipments/admin/order/{order_id}/events`
  (update delivery status), GET `/shipments/admin/list`
- **Returns**: GET `/returns/policy`, `/returns/eligibility/{order_id}`; POST `/returns`, POST `/returns/{id}/images`, POST `/returns/{id}/cancel`;
  GET `/returns`, `/returns/{id}`; admin: GET `/returns/admin/list`, `/returns/admin/{id}`, POST `/returns/{id}/approve|reject|receive|complete-refund`
- **Refunds**: GET `/returns/refunds/history` (mine), POST `/returns/orders/{order_id}/refund-request` (paid, cancelled orders);
  admin refund tools from Phase 6 still apply (`/payments/{id}/refunds`, `/payments/refunds/{id}/complete`)

## How it works
- **Shipping fee** = selected method's `base_fee`, or 0 once the goods total (after discounts) reaches its `free_threshold`.
  Order and shipment store a snapshot of method name and fee, so later edits don't change old orders.
- **Shipment status drives the order**: admin events `shipped`/`in_transit`/`out_for_delivery` move the order to `shipped`
  (stepping through `processing` if needed), `delivered` → order `delivered` (COD becomes paid, sold counts update),
  `returned_to_sender` → order `returned`. `delivery_failed` is recorded without changing the order. The order must be confirmed first;
  cancelled orders show shipment status `cancelled` and reject events. Use shipment events (not the raw order-status endpoint) to ship/deliver,
  so both stay in sync.
- **Return eligibility**: order must be `delivered` and inside the return window (measured from the delivered timestamp in the order history);
  per item you can return at most what you bought minus quantities already in open/approved/received requests.
- **Return flow**: requested → approved/rejected (admin) → received (admin; optional restock; creates the pending refund)
  → refunded (admin completes the payout). Customers can cancel while `requested`. Evidence: up to 5 images (JPEG/PNG/WebP, 5 MB each).
- **Refund amount** = value of returned items minus their proportional share of the order's promo discount. Delivery fee is not refunded.
  The order becomes `returned` once every item has been received back, and `refunded` when its refunds are paid out.
- **Cancelled paid orders**: the customer can request a refund for the remaining paid balance; an admin completes it.

## NOT implemented / needs credentials
- No courier API is called. `app/services/couriers.py` only builds tracking links; to integrate a real courier (needs its API credentials)
  add an adapter class there and register it in `COURIERS`.
- Gateway-side refund payouts are still manual (admin marks the refund completed).
- Return pickup scheduling, return shipping labels, and customer/admin notifications (Phase 8 will subscribe to the events
  `shipment.status_changed`, `return.requested`, `return.status_changed`).
- Tested on SQLite with stubbed Phase 1-3 tables; Postgres DDL compiles, but the migration has not run against your real database.
