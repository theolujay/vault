# Vault Architecture

Vault is a Django REST Framework savings and investment API that integrates with
the Cowrywise Embed API as its financial backend. Vault does not move money
itself; it orchestrates Embed calls, records state transitions, reconciles
ambiguous outcomes, and notifies users.

This document is the technical architecture reference. Product overview lives in
[README.md](README.md). Delivery phases and future work live in
[ROADMAP.md](ROADMAP.md).

## Architectural Questions

This document answers:

1. What runtime components make up Vault?
2. How does Vault make financial operations retry-safe?
3. How do withdrawals move through the system?
4. How are notifications delivered without duplicates?
5. How does Vault recover when the financial backend or workers fail?

## Glossary

| Term | Meaning |
| --- | --- |
| Embed API | Cowrywise financial backend used for accounts, deposits, savings plans, investments, and withdrawals. |
| `embedpy` | Python SDK wrapper around the Cowrywise Embed REST API. |
| Ledger record | Durable database row written before a gateway call to record the intended financial operation. |
| Idempotency key | Deterministic key derived from semantic operation fields so retries do not create duplicate side effects. |
| Withdrawal | User request to move money out through the Embed API. |
| Reconciliation | Background process that resolves ambiguous gateway outcomes against Embed records. |
| Ambiguous response | Timeout, network failure, or unknown Embed result where Vault cannot prove success or failure. |
| Notification | User-visible message generated from a state transition or product event. |
| Dead letter queue | Store of jobs that exceeded retry policy and require failure handling. |
| Configuration | Database-backed singleton for retry limits, notification routing, rate limits, credentials, and feature flags. |
| Materialized view | PostgreSQL precomputed result used to serve portfolio performance quickly. |

## Components

```plaintext
                              Client
                                |
                                v
                         [ Vault API ]
                   Django REST Framework
                   Gunicorn + Uvicorn ASGI
                                |
          +---------------------+---------------------+
          |                     |                     |
          v                     v                     v
   [ PostgreSQL ]           [ Redis ]            [ Embed API ]
   users, ledger,           Celery broker,       Cowrywise savings
   state machines,          dedupe keys,         and investment
   notifications,           Channels layer       backend
   config, portfolio
          ^
          |
          +---------------------+---------------------+
                                |
                                v
                         [ Celery Workers ]
                                |
       +------------------------+------------------------+
       |                        |                        |
       v                        v                        v
[ Withdrawal Queue ]   [ Notification Queue ]    [ Celery Beat ]
 Embed calls, retry,    fan-out coordinator,      reconciliation,
 state transitions      email worker, push worker portfolio refresh
       |                        |
       v                        v
[ Reconciliation ]       [ SendGrid / FCM / APNs ]
       |
       v
[ Dead Letter Queue ] -> [ Failure Handler ]
```

## Core Flows

### User Initiates a Withdrawal

1. The API authenticates the user and validates the withdrawal request.
2. Vault derives an idempotency key from semantic fields such as
   `user_id + operation_type + amount + session_reference`.
3. Vault writes the ledger or withdrawal record before calling Embed.
4. A Celery task is queued on the `withdrawals` queue.
5. The API returns `202 Accepted`; it does not block on the gateway.
6. The withdrawal worker reads the existing database record.
7. The worker calls the Embed API with the same idempotency key.
8. A confirmed success transitions the withdrawal to `SETTLED`.
9. A confirmed gateway failure transitions the withdrawal to `FAILED`.
10. A timeout or ambiguous result transitions it to
    `REQUIRES_RECONCILIATION`.
11. Each state transition records a notification event.

The database write before the gateway call is load-bearing. If a process crashes
after the gateway call but before a local write, Vault loses the only local proof
that money may have moved.

### Reconciliation Resolves Ambiguous Withdrawals

1. Celery Beat periodically enqueues a reconciliation pass.
2. The reconciliation worker selects withdrawals in `REQUIRES_RECONCILIATION`.
3. For each record, it queries Embed using the operation reference and
   idempotency key.
4. If Embed confirms settlement, Vault transitions the withdrawal to `SETTLED`.
5. If Embed confirms failure or absence after the configured window, Vault
   transitions the withdrawal to `FAILED`.
6. If Embed is still unavailable or inconclusive, the record remains
   `REQUIRES_RECONCILIATION` for a later pass.

`REQUIRES_RECONCILIATION` is user-facing as "we are confirming your withdrawal,"
not as failure.

### Notification Fan-Out

1. A domain event creates a `Notification` row with a notification type.
2. The fan-out coordinator loads channel priority from `Configuration`.
3. It enqueues per-channel tasks, such as email or push.
4. Each channel worker computes a dedupe key from
   `notification_id + user_id + channel`.
5. If Redis already has the dedupe key, the worker exits without sending.
6. If not, the worker writes the key and calls the provider.
7. Retryable provider failures follow Celery retry policy.
8. Permanent failures mark provider-specific state, such as stale push tokens.
9. Exhausted jobs go to the dead letter queue and failure handler.

Idempotency lives at the worker level because coordinator retries, worker
crashes, and duplicate Celery execution can all happen after fan-out.

### Portfolio Performance Read

1. The API receives a portfolio performance request for a user and date range.
2. Transaction reads use a composite index leading with `user_id` and then
   `created_at`.
3. Monthly net performance is served from a materialized view where possible.
4. Celery Beat refreshes the materialized view on a schedule.
5. The endpoint accepts bounded staleness in exchange for fast reads.

Portfolio performance is OLAP-shaped and should not be recomputed from raw
transaction rows on every request at meaningful scale.

### Configuration Change

1. Authorized staff update the database-backed `Configuration` singleton.
2. Runtime components load retry limits, notification routing, rate limits,
   gateway credentials, and feature flags from the singleton.
3. Operational changes take effect without redeploying or restarting the API.

## Enforceable Invariants

These are implementation rules, not suggestions.

1. **A ledger or operation record must be written before every Embed mutation.**
   Gateway calls without durable local intent records can create untraceable
   money movement.

2. **Every mutating financial operation must use an idempotency key.**
   Retries must reuse the same key for the same semantic operation.

3. **Timeouts and unknown gateway responses must not be marked `FAILED`.**
   Unknown outcome means `REQUIRES_RECONCILIATION`, because failure implies the
   operation did not execute.

4. **The API must not block on Embed, provider notifications, or portfolio
   aggregation.**
   Long-running work belongs in Celery after synchronous validation and durable
   writes.

5. **State transitions must be explicit and persisted.**
   Vault should know what happened without re-querying the gateway as the only
   source of local history.

6. **Notification dedupe must happen in channel workers.**
   Coordinators can be retried; workers are the last boundary before provider
   side effects.

7. **Queue isolation must protect user-facing domains.**
   Withdrawal, notification, reconciliation, and portfolio refresh work should
   not share one undifferentiated backlog.

8. **User messaging must reflect truth, not internal convenience.**
   Ambiguous financial states are "confirming," not "failed."

9. **Configuration that controls runtime behavior must be database-backed.**
   Retry limits, notification channel priorities, rate limits, and feature flags
   should not require a deploy for routine operational changes.

10. **Financial reads and writes must be user-scoped.**
    Portfolio, withdrawal, savings, and notification queries must include the
    authenticated user's boundary unless the endpoint is explicitly staff-only.

## Core Data Model

| Model | Represents | Important Fields |
| --- | --- | --- |
| `User` | Authenticated customer | `id`, identity fields, auth metadata |
| `SavingsPlan` | Embed-backed savings or investment plan | `id`, `user_id`, Embed reference, status |
| `Deposit` | Money-in operation | `id`, `user_id`, amount, idempotency key, gateway reference, status |
| `Withdrawal` | Money-out operation | `id`, `user_id`, amount, idempotency key, gateway reference, state, retry metadata |
| `IdempotencyKey` | Application-level duplicate guard | operation type, key hash, request fingerprint, response metadata |
| `Notification` | User message intent | `id`, `user_id`, notification type, state, payload |
| `NotificationConfig` | Channel priority and fallback policy | notification type, channel order, retry policy |
| `DeadLetterRecord` | Exhausted async job | task name, payload, failure reason, retry count |
| `Configuration` | Runtime settings singleton | gateway credentials, retry limits, rate limits, feature flags |
| `PortfolioPerformance` | Materialized aggregate | `user_id`, period, product, net performance fields |

```plaintext
User
 |-- SavingsPlan -- Deposit
 |-- Withdrawal -- IdempotencyKey
 |-- Notification

Configuration -- NotificationConfig
DeadLetterRecord records exhausted async side effects
PortfolioPerformance materializes user/product/month aggregates
```

## State Machines

### Withdrawal Lifecycle

```plaintext
INITIATED --> PENDING --> SETTLED
                    |--> FAILED
                    |--> REQUIRES_RECONCILIATION

REQUIRES_RECONCILIATION --> SETTLED
REQUIRES_RECONCILIATION --> FAILED
```

`INITIATED` means Vault has accepted the request and recorded intent. `PENDING`
means the gateway operation has been dispatched or is in progress. `SETTLED` and
`FAILED` are terminal confirmed states. `REQUIRES_RECONCILIATION` is non-terminal
and means the outcome is unknown.

### Notification Lifecycle

```plaintext
CREATED --> QUEUED --> SENT
                 |--> RETRYING --> SENT
                 |          |--> DEAD_LETTERED
                 |--> SKIPPED_DUPLICATE
                 |--> PERMANENT_FAILURE
```

Provider-specific permanent failures, such as invalid push tokens, should not be
retried indefinitely.

## Failure Model

Vault assumes gateway calls, workers, brokers, and providers will fail. Recovery
comes from idempotency keys, durable operation records, explicit states,
reconciliation, and dead letter handling.

| Failure | Recovery Behavior |
| --- | --- |
| API crashes before queuing worker | The durable operation record exists and can be picked up by a recovery scan. |
| Worker retries a withdrawal task | The same idempotency key is reused, so Embed and Vault both dedupe the operation. |
| Embed times out | The withdrawal moves to `REQUIRES_RECONCILIATION`, not `FAILED`. |
| Embed returns confirmed failure | The withdrawal moves to `FAILED` and triggers failure notification policy. |
| Worker crashes after Embed success before local update | Reconciliation resolves the gateway reference or idempotency key to `SETTLED`. |
| Webhook never arrives | Periodic reconciliation remains the source of recovery. |
| Redis loses notification dedupe keys | PostgreSQL notification state and provider response logs remain the durable audit trail; Redis dedupe is a short-term side-effect guard. |
| Push provider rejects a stale token | The token is marked stale and fallback policy decides whether another channel should be attempted. |
| Notification worker exhausts retries | A `DeadLetterRecord` is written for failure handling and audit. |
| Materialized view refresh fails | The previous view remains readable; the failure is logged and retried on the next scheduled pass. |

## Design Decisions

### Embed API as the Financial Backend

Vault does not implement its own investment or savings engine. The Cowrywise
Embed API handles account creation, deposits, savings plan creation, investments,
and withdrawals. Vault is the orchestration layer around Embed: idempotency,
state, reconciliation, caching, and notifications.

This boundary is deliberate. Financial product logic belongs in the regulated
backend. Vault's job is to call that backend correctly and recover when calls
fail.

### Idempotency Key Design

Idempotency keys are deterministic hashes of semantically meaningful fields, such
as `user_id + operation_type + amount + session_reference`. A pure UUID is not
enough because a client crash before storing the UUID could create a new key on
retry.

The key is created before the Embed call and reused on every retry. This gives
Vault application-level dedupe and lets Embed apply gateway-level dedupe where
supported.

### Celery and Named Queues

Vault uses named queues so failure or backlog in one domain does not starve
another:

- `withdrawals` handles Embed calls and state transitions.
- `notifications` handles fan-out coordination and delivery.
- `reconciliation` handles ambiguous financial records.
- portfolio refresh work is scheduled by Celery Beat.

Retries should use exponential backoff capped at a configured maximum, plus
random jitter to avoid synchronized retry storms against a recovering gateway.

### Notification Idempotency at the Worker Level

The final side-effect boundary is the channel worker. A fan-out coordinator can
retry safely because email and push workers perform their own dedupe check before
calling SendGrid, FCM, or APNs.

Each worker must distinguish retryable provider errors from permanent provider
errors. Permanent failures should update local state and let fallback policy
decide the next channel.

### Fallback Configuration per Notification Type

Each notification type has channel priority configuration. A transaction alert
can attempt push first and then email. A campaign can be email-only. A security
alert can use multiple channels.

This belongs in `Configuration` or `NotificationConfig`, not hardcoded worker
branches, so operations can change behavior without a deploy.

### Portfolio Performance

Portfolio performance reads aggregate historical transaction and product data.
The transactional tables should have composite indexes for common read shapes,
especially `(user_id, created_at)`.

Monthly net performance is precomputed in a PostgreSQL materialized view and
refreshed on a schedule. Reads become index lookups instead of repeated
aggregations over raw transaction rows.

### Database-Driven Configuration

Gateway credentials, retry limits, notification rate limits, channel fallback
rules, and feature flags live in a `Configuration` singleton. The singleton is
enforced by writing to `pk=1` and loading with `get_or_create(pk=1)`.

Staff-only internal endpoints can expose configuration management, but normal
user-facing code should only read the effective runtime configuration.

### Docker Compose and Swarm

Local development runs with Docker Compose. The production target is a Docker
Swarm stack deployed from a closely related Compose file, with Traefik handling
routing and TLS.

This keeps the local and production topology close while adding production
restart policies and rolling updates. Multi-node high availability is roadmap
scope, not an MVP assumption.

## Operational Constraints

- PostgreSQL is the durable source of truth for financial operation state.
- Redis may be used for broker and short-lived dedupe state, but not as the only
  audit record for financial side effects.
- Celery workers should be deployed per named queue so each domain can scale and
  fail independently.
- Reconciliation must run even if webhooks are implemented later; webhooks are an
  optimization, not the only recovery path.
- Materialized views should use `REFRESH MATERIALIZED VIEW CONCURRENTLY` once
  production read availability requires it.
- Staff configuration endpoints must be isolated from public user routes.
- Production logs should be structured and must not leak secrets, tokens, or raw
  payment credentials.
- MVP deployment targets a single-node Docker Swarm stack. Multi-node operation
  is tracked in [ROADMAP.md](ROADMAP.md).

## Repository Structure

```text
.
├── vault/                      Django project bootstrap
│   ├── settings/               Environment-specific settings
│   ├── celery.py               Celery app, task routing, beat schedule
│   └── urls.py                 API route registration
├── apps/
│   ├── accounts/               User registration and authentication
│   ├── savings/                Savings plan lifecycle and Embed integration
│   ├── withdrawals/            Withdrawal state machine and reconciliation
│   ├── portfolio/              Performance endpoint and materialized views
│   ├── notifications/          Fan-out, channel workers, DLQ handling
│   └── config_manager/         Singleton configuration and internal API
├── migrations/                 Ordered SQL migrations
├── docker/                     Dockerfiles and entrypoint scripts
├── infra/                      Swarm stack files and Traefik config
├── tests/                      pytest suite
├── scripts/                    Utility scripts
├── ARCHITECTURE.md             This document
├── ROADMAP.md                  Delivery phases and future evolution
├── compose.yml                 Local development stack
├── Makefile                    Development workflow
└── README.md                   Product overview and setup
```

## Trade-offs and Open Questions

### Embed API Idempotency Support

Vault assumes Embed accepts and deduplicates by idempotency key on all mutating
endpoints. If Embed does not support this consistently, reconciliation becomes
the primary correctness mechanism rather than a recovery path. This must be
verified before production.

### Materialized View Refresh Cost

PostgreSQL `REFRESH MATERIALIZED VIEW` is a full recompute unless the design
evolves. At moderate volume, a scheduled nightly refresh is acceptable. At higher
volume, use concurrent refreshes or partitioned aggregate strategies.

### Push Notification Delivery Guarantees

FCM and APNs are best-effort. Vault can log provider responses, but it cannot
prove device-level delivery. For transaction confirmations, email should remain
the authoritative fallback channel.

### MySQL vs PostgreSQL

Cowrywise's production stack uses MySQL, while Vault targets PostgreSQL. The
portfolio indexing and materialized-view strategy depends on PostgreSQL behavior.
If Vault must run beside Cowrywise infrastructure, this database choice needs a
deliberate compatibility decision.

## Reference Documentation

### Cowrywise

- **Embed API:** [Reference](https://developers.cowrywise.com/reference/welcome)
- **embedpy SDK:** [GitHub](https://github.com/cowrywise/embedpy)

### Django

- **Django REST Framework:** [Docs](https://www.django-rest-framework.org)
- **Celery with Django:** [First Steps](https://docs.celeryq.dev/en/stable/django/first-steps-with-django.html)
- **Celery Beat:** [Periodic Tasks](https://docs.celeryq.dev/en/stable/userguide/periodic-tasks.html)

### PostgreSQL

- **Composite Indexes:** [Index Types](https://www.postgresql.org/docs/current/indexes-types.html)
- **Materialized Views:** [CREATE MATERIALIZED VIEW](https://www.postgresql.org/docs/current/sql-creatematerializedview.html)
- **EXPLAIN ANALYZE:** [Reference](https://www.postgresql.org/docs/current/sql-explain.html)

### Infrastructure

- **Docker Swarm:** [Swarm Mode Overview](https://docs.docker.com/engine/swarm/)
- **Traefik:** [Docs](https://doc.traefik.io/traefik/)
- **GitHub Actions:** [Docs](https://docs.github.com/en/actions)

### Observability

- **Prometheus:** [Getting Started](https://prometheus.io/docs/prometheus/latest/getting_started/)
- **New Relic Python Agent:** [Introduction](https://docs.newrelic.com/docs/apm/agents/python-agent/getting-started/introduction-new-relic-python/)
