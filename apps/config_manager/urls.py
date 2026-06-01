from django.urls import path

from apps.config_manager.views import ConfigurationView

urlpatterns = [
    path("internal/config/", ConfigurationView.as_view(), name="config-manage"),
]
