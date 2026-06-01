from django.db import models


class NotificationType(models.TextChoices):
    DEPOSIT_CONFIRMED = "deposit_confirmed", "Deposit Confirmed"
    WITHDRAWAL_INITIATED = "withdrawal_initiated", "Withdrawal Initiated"
    WITHDRAWAL_SETTLED = "withdrawal_settled", "Withdrawal Settled"
    WITHDRAWAL_FAILED = "withdrawal_failed", "Withdrawal Failed"
    PLAN_CREATED = "plan_created", "Plan Created"
    PLAN_MATURED = "plan_matured", "Plan Matured"
    RECONCILIATION_REQUIRED = "reconciliation_required", "Reconciliation Required"


class NotificationConfig(models.Model):
    notification_type = models.CharField(
        max_length=50,
        choices=NotificationType.choices,
        unique=True,
    )
    channel_priority = models.JSONField(
        default=list,
        help_text='Ordered list of channels, e.g. ["email", "push", "sms"]',
    )
    max_retries = models.PositiveSmallIntegerField(default=3)
    retry_backoff_seconds = models.PositiveSmallIntegerField(default=60)
    enabled = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Notification Config"
        verbose_name_plural = "Notification Configs"

    def __str__(self):
        return self.notification_type
