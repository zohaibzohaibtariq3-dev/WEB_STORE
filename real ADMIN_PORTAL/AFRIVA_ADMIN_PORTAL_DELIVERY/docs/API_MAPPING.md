# Admin API mapping

The portal calls the existing FastAPI routes; it does not duplicate business logic.

| Admin view | API |
|---|---|
| Login | `POST /api/v1/auth/login` |
| Dashboard | `GET /api/v1/admin/dashboard?days=30` |
| Revenue | `GET /api/v1/admin/dashboard/revenue` |
| Products | `GET /api/v1/products/admin/list` |
| Low stock | `GET /api/v1/admin/products/low-stock` |
| Orders | `GET /api/v1/orders/admin/list` |
| Update order | `PATCH /api/v1/orders/{id}/status` |
| Customers | `GET /api/v1/admin/users` |
| Returns | `GET /api/v1/returns/admin/list` |
| Payments | `GET /api/v1/payments/admin/list` |
| Refunds | `GET /api/v1/admin/refunds` |
| Categories | `GET /api/v1/categories` |
| Brands | `GET /api/v1/brands` |
| Infra monitoring | `GET /api/v1/admin/monitoring/overview` |

All protected routes require the access token issued by the existing login endpoint and the backend's `admin` role check. Verify exact response fields in `/docs` for your deployed revision.
