from django.db import models


class Configuration(models.Model):
    cowrywise_api_key = models.CharField(max_length=255, blank=True)
    cowrywise_api_base_url = models.CharField(
        max_length=255,
        default="https://api.cowrywise.com",
    )
    cowrywise_sandbox = models.BooleanField(default=True)

    task_max_retries = models.PositiveSmallIntegerField(default=3)
    notification_max_retries = models.PositiveSmallIntegerField(default=3)
    withdrawal_max_retries = models.PositiveSmallIntegerField(default=3)

    email_rate_limit_per_hour = models.PositiveIntegerField(default=200)
    sms_rate_limit_per_hour = models.PositiveIntegerField(default=50)

    enable_withdrawals = models.BooleanField(default=True)
    enable_deposits = models.BooleanField(default=True)
    enable_notifications = models.BooleanField(default=True)
    maintenance_mode = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Configuration"
        verbose_name_plural = "Configuration"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def get_config(cls):
        config, _ = cls.objects.get_or_create(pk=1)
        return config
