# Biashara Buddy Enterprise Infrastructure Edition 2.2

## Deploy
Build command:

    pip install -r requirements.txt

Start command:

    gunicorn -c gunicorn.conf.py app:app

Configure secrets in the hosting provider, never in source control. Required production values include a long random `SECRET_KEY`, `COOKIE_SECURE=1`, persistent `DATABASE_PATH`, persistent `UPLOAD_DIR`, and `WEBHOOK_ENCRYPTION_KEY`. Configure `RATELIMIT_STORAGE_URI` with a managed Redis instance. S3-compatible storage is optional; set `S3_BUCKET`, `S3_REGION`, `S3_ENDPOINT_URL` (if needed), `S3_PUBLIC_BASE_URL`, and access credentials.

## Webhook worker
Run `python ops/webhook_worker.py` as a separate worker only when it can access the same SQLite database file and Redis service as the web process. It uses a Redis lock to reduce concurrent dispatch. Keep backups and monitor retries. Do not use an isolated local disk on a separate host.

## Payment reconciliation
The Daraja callback creates a `payment_ledger` entry only after amount, phone and receipt checks pass. The unique `mpesa_payment_id` prevents duplicate ledger rows on callback replay. An administrator can download `/admin/finance/reconciliation.csv` after signing in. Compare exported entries with official M-Pesa statements. The ledger is not a settlement or split-payment facility.

## Operational snapshot
An authenticated administrator can request `/admin/operations/metrics`. It reports coarse record counts and intentionally excludes customer-identifying data. `/health` is a liveness probe; `/ready` checks database and configured storage reachability.

## Database and scaling limitations
This release continues to use SQLite and direct `sqlite3` calls. PostgreSQL runtime support has not been implemented. Do not set `DATABASE_PATH` to a PostgreSQL URL and do not deploy multiple web replicas against a local SQLite file. Before PostgreSQL production use, implement a database abstraction and migration set, migrate a copy of production data, verify row counts and financial totals, test all workflows in staging, and retain a rollback snapshot.

## Storage migration
S3-compatible storage handles new image uploads when configured. Existing local uploads are not automatically copied. Copy them with a verified migration utility, preserve their public references, and test all shop/product photos before removing the old persistent disk.

## Payment and seller settlement safety
Daraja STK acknowledgement is not payment confirmation. Only the validated callback marks a payment verified. This app currently uses its configured platform shortcode; it does not automatically split funds or settle independent sellers. Production merchant onboarding, credentials, refunds, reconciliation and seller payout arrangements must be handled by the authorised business operator with the payment provider.

## Validation boundaries
Run `python -m py_compile app.py` and `python -m pytest -q`. These checks do not replace live Render deployment testing, Daraja sandbox/production tests, security review, backup restoration drills, accessibility checks or load testing. Flask was not installed in the isolated build environment during this packaging run, so a live Flask test-client/browser test was not performed here.
