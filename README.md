# Vault

Vault is a Django REST Framework API for savings, withdrawals, portfolio
performance, and user notifications. It integrates with the Cowrywise Embed API
as the financial backend and focuses on making financial operations retry-safe,
observable, and recoverable.

Vault does not implement a savings or investment engine. It records local intent,
calls Embed with deterministic idempotency keys, reconciles ambiguous outcomes,
and keeps users informed through notification workflows.

## Product Surfaces

- **Backend API**: Django REST Framework service for accounts, savings,
  withdrawals, portfolio reads, and notification state.
- **Financial orchestration**: Embed API calls wrapped with idempotency,
  persisted state transitions, retries, and reconciliation.
- **Workers**: Celery queues for withdrawals, notifications, reconciliation, and
  portfolio refresh work.
- **Notification system**: fan-out coordinator plus email and push workers with
  per-channel dedupe.
- **Operations layer**: PostgreSQL, Redis, Celery Beat, Traefik, and Docker
  Swarm deployment path.

## Core Features

- Deterministic idempotency keys for mutating financial operations.
- Ledger write before every Embed mutation.
- Explicit withdrawal state machine with `REQUIRES_RECONCILIATION` for unknown
  outcomes.
- Celery-based async processing for gateway calls and notifications.
- Scheduled reconciliation for ambiguous withdrawals.
- Notification fan-out with worker-level duplicate prevention.
- Portfolio performance reads backed by indexes and materialized views.
- Database-backed runtime configuration for retry limits, channel priorities,
  rate limits, credentials, and feature flags.

## Runtime Stack

- **Django REST Framework**: API layer.
- **Celery + Celery Beat**: background jobs and schedules.
- **PostgreSQL**: durable financial state, configuration, and portfolio data.
- **Redis**: Celery broker, short-lived dedupe keys, and channel layer.
- **Cowrywise Embed API**: financial backend.
- **SendGrid, FCM, APNs**: notification providers.
- **Docker Swarm + Traefik**: production deployment target.

## Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md): runtime components, financial flows,
  invariants, data model, state machines, failure recovery, and design decisions.
- [ROADMAP.md](ROADMAP.md): MVP scope, reliability work, portfolio performance,
  operations work, and future evolution.

## Target Repository Shape

```text
.
├── config/                   Django settings, Celery app, URL routing
├── apps/
│   ├── accounts/             User registration and authentication
│   ├── savings/              Savings plans, deposits, Embed integration
│   ├── withdrawals/          Withdrawal state machine and reconciliation
│   ├── portfolio/            Performance endpoint and materialized views
│   ├── notifications/        Fan-out, channel workers, dead letter handling
│   └── config_manager/       Database-backed runtime configuration
├── migrations/               Ordered SQL migrations
├── docker/                   Images and entrypoint scripts
├── infra/                    Swarm stack and Traefik configuration
├── tests/                    pytest suite
├── scripts/                  Utility scripts
├── ARCHITECTURE.md           System architecture reference
├── ROADMAP.md                Delivery phases and future evolution
├── compose.yml               Local development stack
├── Makefile                  Development workflow
└── README.md
```

This repository currently contains the product and architecture documentation.
The target implementation shape above is the structure the architecture is
written around.

## External References

- [Cowrywise Embed API](https://developers.cowrywise.com/reference/welcome)
- [embedpy SDK](https://github.com/cowrywise/embedpy)
- [Django REST Framework](https://www.django-rest-framework.org)
- [Celery](https://docs.celeryq.dev/en/stable/)
- [PostgreSQL Materialized Views](https://www.postgresql.org/docs/current/rules-materializedviews.html)
- [Docker Swarm](https://docs.docker.com/engine/swarm/)
- [Traefik](https://doc.traefik.io/traefik/)
