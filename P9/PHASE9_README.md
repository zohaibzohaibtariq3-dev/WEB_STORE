# Afriva Backend — Phase 9: Admin Dashboard APIs

Requires Phases 4-8. No new tables, no migration, and nothing from earlier phases is overwritten.

## Install
1. Unzip into `backend/`.
2. `app/main.py` — add:

       from app.routers.management import router as management_router
       app.include_router(management_router, prefix="/api/v1")

3. Optional env var: `LOW_STOCK_THRESHOLD=5` (items at or below this count as low stock).
4. Tests: `pytest app/tests/test_admin.py -v`
   (SQLite by default. With `TEST_DATABASE_URL` the dashboard tests run on Postgres; the tests that use a stand-in `users` table are skipped.)

## New endpoints (/api/v1/admin — admin only; customers get 403)
- GET `/admin/dashboard?days=30` — totals (users, products, orders), revenue (gross / refunded / net, overall and for the period),
  orders by status, "needs attention" counters (pending orders, bank payments awaiting confirmation, return requests, pending reviews,
  open refunds, low-stock items), 10 recent orders with customer, best sellers, low-stock list.
- GET `/admin/dashboard/revenue?days=30&group=day|month` — paid revenue time series.
- GET `/admin/products/best-selling`, GET `/admin/products/low-stock?threshold=` — per variant (color/size) or per simple product.
- GET `/admin/refunds?status=pending|completed|failed` — every refund with order number and payment reference.
- GET `/admin/users` (`q`, `is_active`, `role`, pagination), GET `/admin/users/{id}` (with order / spend / review / return stats),
  PATCH `/admin/users/{id}/status` (activate/deactivate), PATCH `/admin/users/{id}/role` (`admin` | `customer`).
  Admins cannot change their own status or role here, and there is no user deletion (deactivate instead; orders must keep their owner).

## Where every "Manage …" capability lives
| Capability | Endpoints (all admin-only) |
|---|---|
| Dashboard statistics, best sellers, low stock, recent orders | `/admin/dashboard`, `/admin/products/*` (this phase) |
| Users | `/admin/users*` (this phase) |
| Products, variants, images, colors, sizes | `/products` POST/PATCH/DELETE, `/products/{id}/variants`, `/products/{id}/images`, `/products/admin/list` (Phase 4) |
| Categories, brands | `/categories`, `/brands` POST/PATCH/DELETE (Phase 4) |
| Orders | `/orders/admin/list`, `/orders/admin/{id}`, PATCH `/orders/{id}/status`; shipments `/shipments/admin/*` (Phases 6-7) |
| Payments | `/payments/admin/list`, `/payments/{id}/confirm|reject`, `/payments/methods/{code}` (Phase 6) |
| Refunds | `/admin/refunds` (this phase), `/payments/{id}/refunds`, `/payments/refunds/{id}/complete`, `/returns/admin/*` (Phases 6-7) |
| Shipping methods / delivery fees | `/shipments/methods*` (Phase 7) |
| Reviews | `/reviews/admin/list`, `/reviews/{id}/approve|reject`, DELETE `/reviews/admin/{id}` (Phase 8) |
| Promo codes | `/promo-codes` (Phase 5) |
| FAQs, policies, homepage banner and other content | `/content/faqs*`, `/content/pages*` (Phase 8) |
| Newsletter subscribers | `/newsletter/admin/*` (Phase 8) |
| Notifications | `/notifications/admin/send|list|review-reminders` (Phase 8) |

## Important: users table adapter
I could not see your Phase 3 user model, so `app/services/admin_users.py` inspects the `users` table and uses whichever of these columns exist:
`email, username, first_name, last_name, phone, account_type, brand_name, is_active (or active), is_verified (or is_email_verified / email_verified),
created_at, last_login`, and for roles either a `role` column, an `is_admin` / `is_superuser` boolean, or `role_id` + a `roles` table with a `name` column.
- Password hashes and tokens are never selected or returned.
- If something is missing the API answers `409` with a clear message (for example "Your users table has no is_active column") instead of guessing.
- If your column names differ, edit the `CANDIDATES` dictionary at the top of that file.
- Check that `app/core/permissions.py` (Phase 4) recognises your admin users the same way (`is_admin`, `is_superuser` or `role == "admin"`).
- Deactivating an account only sets the flag; whether your Phase 3 login/refresh code rejects inactive users is up to that code — please verify it does.

## How the numbers are defined
- **Revenue** counts payments with status paid / partially_refunded / refunded; **refunded** counts completed refunds; **net = gross − refunded**.
  Amounts are summed as stored (single currency, `CURRENCY` env). COD revenue appears once the order is delivered.
- **Best sellers** count units and line totals from confirmed / processing / shipped / delivered orders inside the period (pending and cancelled orders excluded).
- **Low stock** only looks at active products; products with variants are reported per variant.
- The daily revenue series groups by the payment date in the database's timezone (UTC on a default Postgres).

## Not included
- Export to CSV/Excel, audit log of admin actions, and per-admin permissions (any admin can do everything) — add these if you need them.
- Tested on SQLite with a stand-in users table; not yet run against your real Postgres schema.
