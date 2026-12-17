# Afriva Backend

FastAPI + PostgreSQL + SQLAlchemy 2.0 backend for the Afriva fashion e-commerce site. **Backend only.**

## Status
| Phase | Scope | Status |
|---|---|---|
| 1 | Setup, config, DB connection, Alembic, error handling, tests | Done |
| 2 | 41 SQLAlchemy models, Pydantic schemas, Alembic migration | Done |
| 3 | Auth, email OTP, JWT rotation, profiles, countries | Done |
| 4-10 | Products, cart, orders, ... | Pending |

## Local setup (Windows PowerShell / macOS / Linux)
```bash
# 1. PostgreSQL: create user + databases (psql as superuser)
CREATE USER afriva WITH PASSWORD 'afriva_pass';
CREATE DATABASE afriva_db OWNER afriva;
CREATE DATABASE afriva_test_db OWNER afriva;

# 2. Python env
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Config
cp .env.example .env               # Windows: copy .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(64))"   # paste into SECRET_KEY

# 4. Migrate, load reference data, create an admin, run
alembic upgrade head
python -m app.cli load-countries
python -m app.cli create-admin admin@afriva.com admin   # prompts for a password
uvicorn app.main:app --reload
```
Docs: http://localhost:8000/docs · http://localhost:8000/redoc · http://localhost:8000/openapi.json

## Commands
| Task | Command |
|---|---|
| Run tests (uses `TEST_DATABASE_URL` only) | `pytest` |
| New migration | `alembic revision --autogenerate -m "message"` |
| Apply migrations | `alembic upgrade head` |
| Roll back one | `alembic downgrade -1` |

## Auth design (Phase 3)
- Register -> 6-digit email OTP (15 min, max 5 attempts, HMAC-hashed in DB) -> verify -> account active -> login.
- Access JWT (15 min) + single-use refresh token (rotated each use). Re-using an old refresh token revokes the whole
  session family. Logout / logout-all / password change / reset revoke sessions immediately: every access token
  carries a session-family id that is checked against the DB on each request.
- Password reset: emailed link token (30 min, single use, hash stored), no account enumeration, reuse of the current or
  last 5 passwords is rejected, all sessions are revoked on reset.
- Delete account = soft delete + anonymise (orders/payments stay for accounting).
- Rate limits are in-memory per process (per IP and per email). Use a Redis-backed limiter when running several workers.
- Emails: SMTP via `SMTP_*`; with no `SMTP_HOST` they are only logged (dev). Uploads: local disk (`/uploads`) or
  Cloudinary when its 3 env vars are set (Cloudinary path is mocked in tests, not verified against the live service).

## Schema notes (Phase 2)
- 41 tables (35 required + dress_styles, password_history, payment_webhook_events, shipping_methods, return_request_images, store_settings).
- Enums are VARCHAR + CHECK (no native PG enums). Money is `NUMERIC(12,2)`; DB CHECKs enforce order/line total consistency.
- Stock is per variant (color x size). A product needs >= 1 variant to be sellable.
- Orders snapshot product data and the shipping address; order items survive product deletion.
- `countries` is created empty; Phase 3 loads it from a maintained dataset (pycountry + phonenumbers).
- Request schemas use `extra="forbid"`, so client-sent totals/prices are rejected with 422.

## Conventions
- All routes under `/api/v1`. Success responses return the resource directly; lists use `Page[T]`.
- Errors always: `{"success": false, "error": {"code", "message", "details", "request_id"}}`.
- Money = `Numeric`/`Decimal`, never float. Services own transactions.
- Tests force `ENVIRONMENT=testing` and refuse to run unless the DB name contains `test`.

## External services needing credentials (not yet integrated)
SMTP (email OTP/reset), Cloudinary (images), payment provider (online payments/webhooks).
