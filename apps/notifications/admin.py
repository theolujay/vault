from django.contrib import admin

from apps.notifications.models import NotificationConfig


@admin.register(NotificationConfig)
class NotificationConfigAdmin(admin.ModelAdmin):
    list_display = [
        "notification_type",
        "channel_priority",
        "max_retries",
        "enabled",
    ]
    list_editable = ["enabled"]
