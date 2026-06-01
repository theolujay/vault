from rest_framework import serializers

from apps.config_manager.models import Configuration


class ConfigurationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Configuration
        exclude = ["created_at", "updated_at"]
