# Security and scope

- No credentials, `.env`, database dump, or private key is included.
- Authentication delegates to the existing AFRIVA login/session implementation.
- Access token is held in `sessionStorage` and cleared on logout or HTTP 401.
- Backend remains authoritative for authorization; hiding a UI item is not security.
- No fake seed admin is created.
- No payment is marked paid from the browser.
- Existing refund completion requires a verified payout reference through the backend.
- Product CRUD, category/brand CRUD, media upload, staff RBAC editing and support ticket workflows require additional UI forms and should be implemented against their exact schemas before being considered complete.
