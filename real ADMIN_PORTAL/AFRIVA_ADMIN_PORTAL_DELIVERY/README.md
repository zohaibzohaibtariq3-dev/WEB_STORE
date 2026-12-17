# AFRIVA Admin Studio

A separate administration frontend that uses the uploaded AFRIVA FastAPI backend and its existing PostgreSQL/Cloudinary services. It does not replace the customer storefront.

## Folder layout
- `frontend/` — React + Vite admin interface.
- `backend/` — the uploaded AFRIVA FastAPI backend source and Alembic migrations.
- `docs/` — API mapping, security notes, original Admin Portal architecture documents and implementation status.

## Run backend (Windows PowerShell)
1. Open the backend folder in a terminal.
2. Create/activate your existing backend virtual environment.
3. Install requirements if needed: `python -m pip install -r requirements.txt`.
4. Copy `.env.example` to `.env` only if you do not already have your real `.env`; fill the real PostgreSQL, SECRET_KEY, email and Cloudinary settings. Never replace your existing secrets with example values.
5. **Do not run `alembic upgrade head` yet.** The uploaded backend audit records a broken fresh-install migration chain and schema drift. First repair and test migrations on a disposable PostgreSQL schema; never experiment on `afriva_db`.
6. Start: `python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`.
7. Swagger: `http://127.0.0.1:8000/docs`.

## Run admin frontend
1. Open `frontend/` in a second terminal.
2. Copy `.env.example` to `.env`.
3. Install dependencies: `npm install`.
4. Start: `npm run dev`.
5. Open the URL printed by Vite (normally `http://127.0.0.1:5173`).
6. Sign in with an existing AFRIVA administrator account. Customer accounts are not granted admin access by the frontend.

## Current working operations
- Live dashboard/revenue and record listings.
- Product/category/brand create, edit and delete.
- Product multi-image upload, category image upload and brand logo upload.
- Order status updates, customer activation/deactivation, return approve/reject.
- Review moderation, promotion-code CRUD, shipping-method CRUD and shipment tracking status events.
- Product variant create/update-stock/delete using existing product color and size attributes.
- Search, pagination, refresh, loading/error handling and sign out.

## Important limitations
See `IMPLEMENTATION_STATUS.md`. In particular, support-ticket endpoints do not exist in the uploaded backend, granular staff roles are not available (backend role enum is admin/customer), and live database/browser E2E verification remains to be done on the target machine. Do not treat this package as production-certified until those checks pass.
