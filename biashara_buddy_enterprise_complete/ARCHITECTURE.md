# Biashara Buddy Enterprise — Architecture and Scale Plan

## Current release topology

- Flask application with embedded Jinja templates.
- SQLite database with additive schema initialization and WAL mode.
- Local persistent upload directory.
- Flask-Limiter; Redis URL can be configured for shared rate limiting.
- Gunicorn threaded workers with conservative defaults.
- Seller-scoped read-only catalogue API keys.
- Webhook event outbox and signed delivery worker for a single-host/shared-volume deployment.
- Request correlation IDs, health/readiness endpoints and security headers.

This topology is a controlled-pilot foundation. SQLite and local files are not a
multi-region architecture and must not be treated as one.

## Target architecture for global growth

```text
Customers / Sellers / Mobile Apps / Partners
                    |
           Global DNS + CDN + WAF
                    |
         API Gateway / Rate Limits
                    |
      Stateless application services
        |       |       |       |
     Identity Catalog Orders Payments
        |       |       |       |
   Managed PostgreSQL (partitioned by domain/tenant as justified)
                    |
          Redis / distributed cache
                    |
       Durable event bus / job queues
          |        |         |
       Search   Notifications  Webhooks
          |
      Search index

Object storage + CDN for media
Central observability, audit, backups and disaster recovery
```

## Staged implementation

### Stage A — controlled enterprise pilot (this release)
- Preserve existing business workflows.
- Add seller product discovery, scoped catalogue API keys, signed webhook outbox,
  integration management and admin audit events.
- Keep deployment conservative while SQLite remains in place.

### Stage B — shared production data layer
- Create PostgreSQL schema and data migration tooling.
- Use explicit migrations, transactional constraints and connection pooling.
- Move images to object storage; store object keys in database records.
- Introduce Redis for distributed rate limits, sessions and cache.
- Replace SQLite worker polling with a durable queue and atomic worker leases.

### Stage C — service boundaries
Split only where operational load justifies it:
- Identity and access
- Catalogue/search
- Cart and order management
- Payments and ledger
- Fulfilment and delivery
- Notifications and webhooks
- Seller business operations

Use versioned APIs, idempotency keys, outbox/inbox patterns and schema contracts.

### Stage D — global readiness
- Multi-region read replicas and regional caching.
- Carefully controlled write ownership and conflict strategy.
- Regional data residency and privacy controls.
- CDN/object storage replication.
- Automated failover and tested point-in-time recovery.
- SLOs, tracing, metrics, alerting and incident runbooks.
- Capacity tests at realistic concurrency and traffic distributions.

## Security controls and remaining review

- Passwords and owner PINs use Werkzeug password hashing.
- API keys are generated with cryptographic randomness; only SHA-256 hashes are stored.
- API keys are seller-scoped and have `catalog:read` scope only.
- Webhook payloads are HMAC-SHA256 signed; signing secrets are encrypted at rest with a dedicated Fernet key.
- Webhook URLs must be HTTPS and are checked against local/private IP destinations
  both at registration and immediately before delivery. Redirects are not followed.
- Integration management actions are written to an audit table.
- Keep secrets in hosting-provider secret storage.

Before production, commission an independent security assessment. Add key rotation,
more granular roles, formal privacy/data-retention policies, abuse detection, rate
limits per API key, webhook delivery leases, dead-letter management, and an
incident-response process.

## Honest capacity statement

No user count is guaranteed by architecture diagrams or code compilation. Billion-
user scale requires distributed systems engineering, large operational budgets,
regional infrastructure, specialist teams and repeated real-world load testing.
This release does not claim to support billions of concurrent users.
