# Remaining work and safe verification plan

## Why some work is intentionally not faked

### Staff permissions
The current `roles` model and admin API support only `admin` and `customer`. There is no persistent staff role/permission schema. A real RBAC implementation needs a reviewed database migration, permission policy, role assignment rules, and tests that prove every write endpoint enforces the policy. A frontend-only role selector would not secure the backend.

### Support tickets
The supplied backend has no support-ticket model, message model, migration, or routes. A functional ticket system requires persistent ticket and message records, customer ownership checks, admin assignment/status transitions, and notifications. A static UI would not satisfy the requested end-to-end requirement.

### Database migration risk
The supplied project audit records an inconsistent migration chain and order/payment/return schema drift. Do not run `alembic upgrade head` against the production database as part of admin setup. Resolve the migration chain on a disposable PostgreSQL schema first, then compare schema and data before any production migration.

## Local validation steps

1. Configure the admin portal backend `.env` from `.env.example` using the existing AFRIVA database and Cloudinary settings. Do not overwrite the canonical backend `.env` or commit secrets.
2. Start the canonical FastAPI backend and verify `/api/v1/health` and `/docs`.
3. Start this portal's frontend with `npm install` then `npm run build`; fix dependency/build issues before deployment.
4. Sign in with an existing administrator account. Verify the server rejects a customer account from all admin routes.
5. In a staging database, exercise product/category/brand CRUD, image upload/delete, product variant create/update/delete, order status, return moderation, review moderation, promo CRUD, shipping-method CRUD and shipment listing.
6. Verify payment/refund actions against a payment-provider sandbox only. Never mark a refund completed unless the provider confirms it.
7. Run the full backend pytest suite and PostgreSQL integration matrix. Keep the production database read-only until all migration and data-preservation checks pass.

## Completion gate

Call the portal production-ready only after the production build succeeds, full tests pass, staging API workflows pass, authorization tests prove access boundaries, image assets are confirmed created/deleted, and migration/schema drift is resolved with a reviewed rollback/backup plan.
