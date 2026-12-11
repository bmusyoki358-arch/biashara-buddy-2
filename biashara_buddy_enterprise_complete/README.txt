BIASHARA BUDDY — ENTERPRISE COMPLETE RELEASE
============================================

WHAT IS INCLUDED
----------------
This release starts from the latest MAX Enterprise application and retains its
existing marketplace, seller and customer accounts, owner PIN protection,
orders, cart, stock/inventory, analytics, expenses, loyalty, promotions, support,
returns, delivery GPS tracking, M-Pesa Daraja integration, admin tools, SEO and
health endpoints.

New working application capabilities in this release:
- Product discovery page with keyword, category, price sorting and pagination.
- Seller-scoped, read-only catalogue API keys. Raw API keys are shown once and
  only SHA-256 hashes are stored. Keys can be revoked by their shop owner.
- Seller webhook registration for order.created and order.updated events.
- Durable SQLite webhook outbox with HMAC-SHA256 signatures, bounded retries,
  retry backoff, HTTPS-only destination checks and private/local IP rejection.
- Admin audit log for integration-key and webhook management actions.
- Existing request IDs, liveness/readiness probes, security headers and rate
  limiting retained.
- Docker, Gunicorn and deployment configuration included.

IMPORTANT: SCALE AND PRODUCTION LIMITATIONS
-------------------------------------------
This is an enterprise-readiness release, NOT a verified billion-user platform.
The current application still uses SQLite for live application data. S3-compatible
image storage is now available as an optional backend, while local uploads remain
the default. It is suitable for a controlled pilot on persistent storage, not
multi-region writes or very large concurrent traffic. A single Flask application process cannot serve
billions of simultaneous users.

Do not scale multiple hosts/regions against the same SQLite file. Before adding
web replicas, complete the PostgreSQL runtime data-access migration, migrate
existing uploads to object storage, move the webhook outbox to a durable queue,
and run concurrency/load tests.
The webhook worker currently reads the same SQLite database file. Run it only
on the same host/shared volume as the web app; do not create a separate Render
background service with an isolated local disk and expect it to see the outbox.

RENDER CONTROLLED-PILOT DEPLOYMENT
----------------------------------
Build command:
  pip install -r requirements.txt

Start command:
  gunicorn -c gunicorn.conf.py app:app

Use a persistent disk and configure:
  SECRET_KEY                 unique long random secret
  DATABASE_PATH              persistent disk path, e.g. /var/data/biashara_buddy.db
  UPLOAD_DIR                 persistent disk path, e.g. /var/data/uploads
  COOKIE_SECURE              1
  RATELIMIT_STORAGE_URI      shared Redis URL (recommended)
  WEBHOOK_ENCRYPTION_KEY     Fernet key used to encrypt webhook secrets at rest
  LOG_LEVEL                  INFO

Keep all Daraja and SMS credentials in Render Environment secrets. Never commit
credentials, paste them into chat, or put them in source code. Production M-Pesa
merchant onboarding and credentials must be managed by an authorised business
owner. Current Daraja integration uses the configured central platform merchant
account; it does not automatically split or settle funds to independent sellers.

WEBHOOK WORKER
--------------
The outbox is still stored in SQLite. With shared Redis and the same persistent
SQLite volume mounted by web and worker processes, run:
  python ops/webhook_worker.py

The worker uses a Redis distributed lock to ensure one active dispatcher. Do not
also enable BB_RUN_WEBHOOK_WORKER in the web process. This remains an interim
single-database arrangement, not a horizontally scalable durable queue.

LOCAL TESTING
-------------
  python -m venv .venv
  . .venv/bin/activate        (Windows: .venv\\Scripts\\activate)
  pip install -r requirements-dev.txt
  pytest -q

Docker:
  docker build -t biashara-buddy-enterprise .
  docker run --rm -p 8000:8000 -e SECRET_KEY='set-a-long-random-secret' biashara-buddy-enterprise

API
---
GET /api/v1/seller/catalog
Header: Authorization: Bearer YOUR_API_KEY
Scope: catalog:read (seller's own active shop required)

The endpoint returns only that seller's catalogue. It does not expose customer
PII, orders, payment secrets or other sellers' data. API keys must be treated as
passwords and stored in a server-side secret manager.

Generate a Fernet key for WEBHOOK_ENCRYPTION_KEY with:
  python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
Store the output only in your hosting provider secret manager. If this key is
lost, previously stored webhook signing secrets cannot be decrypted.

Webhook signature:
  X-Biashara-Event: order.created | order.updated
  X-Biashara-Signature: sha256=<hex HMAC-SHA256>
The signature is computed over the exact raw JSON request body using the
webhook signing secret. Verify it with a constant-time comparison.

REQUIRED NEXT ENGINEERING STAGES
-------------------------------
1. PostgreSQL application runtime adapter, schema migration and tested rollback plan (preflight backup/inventory tooling is included, but live PostgreSQL mode is not).
2. Migrate existing images to S3-compatible storage and validate CDN/bucket policies (optional S3 upload support is included).
3. Shared Redis sessions/rate limits/cache.
4. Replace the SQLite webhook outbox with a durable queue, atomic leases and dead-letter handling (Redis-locked interim worker is included).
5. Observability: metrics, traces, alerting and error aggregation.
6. Full payment ledger, reconciliation and authorised seller settlement model.
7. Security review, privacy review, penetration testing and incident response.
8. Multi-region read strategy, backups, point-in-time recovery and restore drills.
9. Android/iOS clients using versioned, documented APIs.
10. Staged load testing and capacity planning at each growth milestone.

No live Render deployment, live Safaricom payment, live SMS, external webhook,
PostgreSQL migration, browser end-to-end test or billion-user load test was
performed as part of this package. Static checks and SQLite/Jinja checks are
reported separately in VALIDATION.txt.


INFRASTRUCTURE READINESS ADDITIONS
----------------------------------
- Optional S3-compatible image uploads: set S3_BUCKET, S3_REGION and S3_PUBLIC_BASE_URL; configure credentials securely. Existing local uploads are not migrated automatically.
- /ready now checks configured image-storage availability.
- Redis-locked webhook worker: ops/webhook_worker.py.
- Online-safe SQLite backup: python ops/backup_sqlite.py.
- PostgreSQL migration preflight: python ops/sqlite_preflight.py --database /path/to/biashara_buddy.db. This creates a consistent backup and table/row inventory only; it does not switch the app to PostgreSQL.
- Operational instructions: ops/PRODUCTION_RUNBOOK.md.

ENTERPRISE INFRASTRUCTURE EDITION 2.2 ADDITIONS
- Verified M-Pesa callback ledger with a unique payment-row constraint to prevent duplicate ledger entries on callback replay.
- Admin-only CSV export at /admin/finance/reconciliation.csv for verified Daraja ledger entries.
- Admin-only operational snapshot at /admin/operations/metrics.
- Optional S3-compatible image storage and Redis-locked webhook worker are included from the preceding infrastructure release.

IMPORTANT ARCHITECTURE STATUS
The web application still uses SQLite and direct sqlite3 SQL. PostgreSQL is NOT a drop-in environment-variable change and this release does not claim PostgreSQL runtime support. Do not point DATABASE_PATH at a PostgreSQL URL. A safe PostgreSQL migration requires a dedicated data migration, SQL compatibility conversion, staging verification and rollback procedure. Do not run multiple app replicas against SQLite.

PAYMENT LEDGER
Only Daraja callbacks that pass the existing amount, phone and receipt checks create a confirmed ledger entry. This is an internal reconciliation record, not a bank statement, seller payout, escrow or split-settlement system. Reconcile it against the official Safaricom/M-Pesa statements. Seller settlements require a separately approved payment-provider arrangement and accounting review.
