from rest_framework import serializers

from apps.notifications.models import NotificationConfig


class NotificationConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationConfig
        exclude = ["created_at", "updated_at"]
        read_only_fields = ["notification_type"]
