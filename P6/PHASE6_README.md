# Afriva Backend — Phase 6: Checkout, Payments, Orders

Requires Phases 4 and 5 (catalog, cart, addresses, promo codes) to be installed first.

## Install (overlay on your project)
1. Unzip into `backend/` (merge folders; no earlier file is overwritten).
2. `app/models/__init__.py` — add:

       from app.models.order import Order, OrderItem, OrderStatusHistory   # noqa: F401
       from app.models.payment import Payment, PaymentMethod, PaymentWebhookEvent, Refund  # noqa: F401

3. `app/main.py` — add:

       from app.routers.commerce import router as commerce_router
       app.include_router(commerce_router, prefix="/api/v1")

4. Migration:

       alembic revision --autogenerate -m "phase 6 orders payments"
       alembic upgrade head

   Creates: orders, order_items, order_status_history, payment_methods, payments, payment_webhook_events, refunds.
   (Optional follow-up: add the FK `promo_code_usages.order_id -> orders.id`, deferred from Phase 5.)
5. `.env` (also add to `.env.example`):

       CURRENCY=USD
       PAYMENT_PROVIDER=generic_hmac
       PAYMENT_PROVIDER_SECRET=<long random string>       # webhook signing secret; without it "online" is hidden/unavailable
       PAYMENT_CHECKOUT_BASE_URL=http://localhost:3000/pay # your frontend payment page
       WEBHOOK_TOLERANCE_SECONDS=300

6. Tests: `pytest app/tests/test_orders_payments.py -v`
   (SQLite by default; `TEST_DATABASE_URL=postgresql+psycopg2://...` for a separate Postgres DB)

## Endpoints (/api/v1)
- **checkout**: GET `/checkout/summary`, POST `/checkout/place-order` (header `Idempotency-Key`)
- **orders**: GET `/orders`, `/orders/{id}`, `/orders/number/{n}`, `/orders/{id}/tracking`; POST `/orders/{id}/cancel`, `/orders/{id}/reorder`;
  admin: GET `/orders/admin/list`, `/orders/admin/{id}`, PATCH `/orders/{id}/status`
- **payments**: GET `/payments/methods`, `/payments`, `/payments/{id}`; POST `/payments/{id}/bank-reference`, `/payments/orders/{order_id}/retry`,
  POST `/payments/webhook/{provider}` (signed); admin: PATCH `/payments/methods/{code}`, GET `/payments/admin/list`,
  POST `/payments/{id}/confirm`, `/payments/{id}/reject`, `/payments/{id}/refunds`, `/payments/refunds/{id}/complete`, GET `/payments/{id}/refunds`

## How it works
- **Placing an order** is one DB transaction: cart row locked, availability re-checked, totals recomputed on the server
  (same `pricing` code as the cart), stock reduced with atomic conditional UPDATEs (never negative, safe for concurrent buyers),
  promo usage recorded atomically, items/address/prices snapshotted, cart emptied. Any failure rolls everything back.
- **Duplicate prevention**: send a unique `Idempotency-Key`; replays return the same order (HTTP 200). Without a key a second
  click finds an empty cart (400). Unique constraint `(user_id, idempotency_key)` backs it up.
- **Statuses**: pending → confirmed → processing → shipped → delivered; cancel from pending/confirmed (customer) or up to processing (admin);
  shipped → returned; delivered → returned; returned/cancelled → refunded. Every change is written to `order_status_history`.
  Cancelling restores stock and releases the promo usage. Delivery increments `products.sold_count`.
- **COD**: payment stays pending and is marked paid automatically when the order is delivered.
- **Bank transfer**: customer submits their transfer reference → `awaiting_confirmation` → admin confirms (order auto-confirmed) or rejects.
  Put your bank details in `payment_methods.instructions` via PATCH `/payments/methods/bank_transfer`.
- **Online**: the order gets a payment with `checkout_url`. The ONLY thing that marks it paid is a webhook with a valid
  HMAC-SHA256 signature (`X-Signature: t=<unix>,v1=hex(hmac(secret, "<t>.<raw body>"))`), within the time tolerance, whose amount and
  currency match. Webhooks are stored by `event_id`, so redelivery is harmless. Body format:
  `{"event_id":"...","type":"payment.succeeded|payment.failed","data":{"reference":"PAY-...","amount":"115.00","currency":"USD"}}`
- **Refunds**: admin records a refund (checked against the refundable balance), then marks it completed; payment becomes
  `partially_refunded` / `refunded`.
- **Events**: `app/services/events.py` emits `order.placed`, `order.status_changed`, `payment.paid`, `payment.failed` after commit.
  Phase 8 (notifications) will subscribe to these.

## NOT implemented / needs credentials
- **No real payment gateway.** `generic_hmac` is a tested, provider-neutral webhook scheme; it does not call Stripe/PayPal/JazzPay etc.
  To go live, add an adapter in `app/services/payment_providers.py` (needs that provider's API keys) or have your gateway/middleware
  send signed webhooks in the format above. Gateway-side refunds are not automated: refunds are recorded and completed by an admin.
- Unpaid online orders are not auto-expired (stock stays reserved until cancelled); an expiry job can be added later.
- Order emails, notifications (Phase 8), shipments/couriers/estimated delivery (Phase 7), returns requests (Phase 7).
- Tested on SQLite with stubbed Phase 1-3 tables; Postgres DDL compiles, but the migration and row-locking
  (`SELECT ... FOR UPDATE`) have not been run against your real Postgres.
