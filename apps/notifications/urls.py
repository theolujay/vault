from django.urls import path

from apps.notifications.views import NotificationConfigList

urlpatterns = [
    path(
        "internal/notification-configs/",
        NotificationConfigList.as_view(),
        name="notification-config-list",
    ),
]
