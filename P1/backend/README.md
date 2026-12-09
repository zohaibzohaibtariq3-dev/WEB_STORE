# Afriva Backend

FastAPI + PostgreSQL + SQLAlchemy 2.0 backend for the Afriva fashion e-commerce site. **Backend only.**

## Status
| Phase | Scope | Status |
|---|---|---|
| 1 | Setup, config, DB connection, Alembic, error handling, tests | Done |
| 2-10 | Models, auth, products, cart, orders, ... | Pending |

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

# 4. Migrate + run
alembic upgrade head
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

## Conventions
- All routes under `/api/v1`. Success responses return the resource directly; lists use `Page[T]`.
- Errors always: `{"success": false, "error": {"code", "message", "details", "request_id"}}`.
- Money = `Numeric`/`Decimal`, never float. Services own transactions.
- Tests force `ENVIRONMENT=testing` and refuse to run unless the DB name contains `test`.

## External services needing credentials (not yet integrated)
SMTP (email OTP/reset), Cloudinary (images), payment provider (online payments/webhooks).
