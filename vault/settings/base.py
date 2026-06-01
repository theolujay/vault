CELERY_TASK_ROUTES = {
    "withdrawals.tasks.*": {"queue": "withdrawals"},
    "notifications.tasks.*": {"queue": "notifications"},
    "reconciliation.tasks.*": {"queue": "reconciliation"},
}

CELERY_BEAT_SCHEDULE = {}
