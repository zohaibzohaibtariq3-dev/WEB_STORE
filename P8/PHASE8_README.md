# Afriva Backend — Phase 8: Reviews, Notifications, Newsletter, Website Content (+ Homepage API)

Requires Phases 4-7. Nothing from earlier phases is overwritten.

## Install
1. Unzip into `backend/`.
2. `app/models/__init__.py` — add:

       from app.models.engagement import Review, ReviewImage, Notification, NewsletterSubscriber   # noqa: F401
       from app.models.content import Faq, WebsiteContent                                          # noqa: F401

3. `app/main.py` — add (the last line is what turns Phase 6/7 events into notifications):

       from app.routers.site import router as site_router
       from app.services.notification_service import register_event_handlers

       app.include_router(site_router, prefix="/api/v1")
       register_event_handlers()        # uses your get_db; or pass register_event_handlers(SessionLocal)

4. Migration:

       alembic revision --autogenerate -m "phase 8 reviews notifications newsletter content"
       alembic upgrade head

   Creates: reviews, review_images, notifications, newsletter_subscribers, faqs, website_content.
5. Optional env vars (defaults shown): `REVIEW_MODERATION=off` (on = new/edited reviews wait for admin approval),
   `REVIEWS_REQUIRE_PURCHASE=true` (false = anyone may review; the verified badge stays buyers-only).
6. Schedule the review reminders (daily cron / task runner) — call as an admin:
   `POST /api/v1/notifications/admin/review-reminders?days=3`
7. Tests: `pytest app/tests/test_site_engagement.py -v` (SQLite by default; `TEST_DATABASE_URL=postgresql+psycopg2://...` for Postgres)

## Endpoints (/api/v1)
- **Reviews**: GET `/reviews` (all approved; `product_id`, `rating`, `min_rating`, `sort=latest|oldest|highest|lowest`, `q`, pagination),
  GET `/reviews/product/{id}` and `/reviews/product/{id}/summary` (average + star distribution), GET `/reviews/eligibility/{product_id}`,
  GET `/reviews/mine`; POST `/reviews`; PATCH/DELETE `/reviews/{id}`; POST/DELETE `/reviews/{id}/images`;
  admin: GET `/reviews/admin/list`, POST `/reviews/{id}/approve|reject`, DELETE `/reviews/admin/{id}`
- **Notifications**: GET `/notifications` (`unread_only`, `type`), GET `/notifications/unread-count`, POST `/notifications/{id}/read`,
  POST `/notifications/read-all`, DELETE `/notifications/{id}`; admin: POST `/notifications/admin/send`, GET `/notifications/admin/list`,
  POST `/notifications/admin/review-reminders`
- **Newsletter**: POST `/newsletter/subscribe`, POST `/newsletter/unsubscribe` (token), POST `/newsletter/unsubscribe-me`;
  admin: GET `/newsletter/admin/subscribers`, `/newsletter/admin/stats`, DELETE `/newsletter/admin/subscribers/{id}`
- **Website content**: FAQs — GET `/content/faqs`; admin GET `/content/faqs/admin`, POST/PATCH/DELETE `/content/faqs[/{id}]`.
  Pages (return policy, privacy, terms, delivery details, support info, company info, banners) — GET `/content/pages`, `/content/pages/{slug}`;
  admin: GET `/content/pages/admin[/{slug}]`, POST `/content/pages`, PATCH/DELETE `/content/pages/{slug}`, POST `/content/pages/{slug}/publish|unpublish`
- **Homepage**: GET `/home` (banner, new arrivals, top sellers, featured products, featured brands, categories, dress styles, stats, reviews),
  GET `/home/stats`. Everything comes from the database; sections are empty lists when there is no data.

## How it works
- **Verified purchase** = the customer has a *delivered* order containing the product. By default only such customers can review.
  One review per customer per product (edit it instead). `products.average_rating` / `total_reviews` are recomputed from approved reviews on every
  create/edit/delete/moderation, so they cannot drift. Reviewer names are stored as a snapshot ("Alice S."; falls back to username/email prefix).
- **Moderation**: with `REVIEW_MODERATION=on`, new and edited reviews are `pending` (hidden, not counted) until an admin approves; rejected reviews keep
  the admin's reason visible to the author, and editing one resubmits it.
- **Notifications** are created from the events emitted in Phases 6-7: order placed / confirmed / processing / shipped / delivered / cancelled /
  returned / refunded, payment received / failed, out for delivery / delivery failed, return requested / approved / rejected / received / refunded.
  Review reminders use a dedupe key, so running the reminder job repeatedly never duplicates them and skips products already reviewed.
  Note: when an admin ships via shipment events the order jumps confirmed → shipped, so there is no separate "processing" notification.
- **Newsletter**: emails are validated and stored lowercase; subscribing twice returns 200 `already_subscribed` (no error, nothing leaked); unsubscribing
  keeps the record as `unsubscribed` and re-subscribing reactivates it. The unsubscribe token is never returned by the API.
- **Content**: page bodies are plain text / Markdown. Input containing `<script`, `javascript:` or inline `on…=` handlers is rejected, but your
  frontend must still render Markdown with a sanitizing renderer (never `innerHTML` raw text).

## NOT implemented / notes
- **No emails are sent.** There is no newsletter confirmation (double opt-in) email, no unsubscribe-link email and no order emails; wiring those needs your
  Phase 3 SMTP helper. Because of that, anyone can subscribe any address — add double opt-in before sending real campaigns. Subscribers can unsubscribe
  with a token (put it in the emails you send; it is stored in `newsletter_subscribers.unsubscribe_token`) or, when logged in, via `/newsletter/unsubscribe-me`.
- Notifications are in-app only (no push/SMS/email) and admin can send to one user at a time (no broadcast).
- Review reminders need a scheduler to call the endpoint; the app does not run background jobs itself.
- `stats.customers` counts every row in your `users` table (admins included).
- Tested on SQLite with stubbed Phase 1-3 tables; Postgres DDL compiles, but the migration has not run against your real database.
