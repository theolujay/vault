# Vault Roadmap

This roadmap tracks delivery phases and future evolution. Architecture
constraints and invariants live in [ARCHITECTURE.md](ARCHITECTURE.md).

## MVP

- Django REST Framework API for savings, withdrawals, portfolio reads, and
  notifications.
- Cowrywise Embed sandbox integration through `embedpy`.
- User registration and authentication.
- Withdrawal lifecycle with deterministic idempotency keys.
- Ledger write before every Embed mutation.
- Explicit withdrawal state machine with `REQUIRES_RECONCILIATION`.
- Celery workers for withdrawal execution.
- PostgreSQL-backed audit trail for financial state transitions.
- Basic notification records for transaction outcomes.

## Reliability

- Reconciliation worker scheduled by Celery Beat.
- Dead letter queue and failure handler for exhausted tasks.
- Notification fan-out with per-worker idempotency.
- Email and push channel workers with retry/permanent-failure distinction.
- Database-driven configuration singleton.
- Configurable retry limits, backoff caps, jitter, and notification channel
  priority.
- Full test suite covering state transitions, idempotency, retries,
  reconciliation, and notification dedupe.
- Target test coverage above 85%.

## Portfolio Performance

- Composite index on `(user_id, created_at)` for transaction history reads.
- Materialized view for monthly net performance by product.
- Scheduled materialized view refresh.
- Query-plan checks for portfolio endpoints.
- Move to concurrent materialized view refresh when read availability requires
  it.

## Operations

- Docker Compose stack for local development.
- Docker Swarm deployment with Traefik for routing and TLS.
- GitHub Actions pipeline for tests, image build, GHCR push, deployment, health
  check, and Slack notification.
- Prometheus metrics endpoint.
- Structured JSON logging.
- Operational dashboards for task failures, reconciliation backlog, notification
  failures, and gateway latency.

## Future Evolution

### Embed API Verification

Before production, verify idempotency behavior for every mutating Embed endpoint
Vault uses. Any endpoint without native gateway-level idempotency needs a stricter
Vault-side reconciliation and duplicate-prevention policy.

### Webhooks

Embed webhooks can reduce reconciliation latency, but they should not replace
scheduled reconciliation. Webhooks are delivery hints; reconciliation remains the
recovery mechanism for missed, duplicated, or delayed webhook events.

### Multi-Node Operation

The initial production target is single-node Swarm. Multi-node Swarm can be added
when availability requirements justify the extra operational complexity. That
work includes shared secrets, replicated worker placement, database backup and
restore strategy, and broker durability decisions.

### Analytics Scale

If portfolio queries outgrow nightly materialized view refreshes, move toward
incremental aggregates, partitioned transaction tables, or a separate analytics
store. The API contract should stay stable while the storage strategy changes.
