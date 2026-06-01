from django.contrib import admin

from apps.config_manager.models import Configuration


@admin.register(Configuration)
class ConfigurationAdmin(admin.ModelAdmin):
    list_display = [
        "cowrywise_sandbox",
        "enable_withdrawals",
        "enable_deposits",
        "enable_notifications",
        "maintenance_mode",
        "updated_at",
    ]
    readonly_fields = ["created_at", "updated_at"]
