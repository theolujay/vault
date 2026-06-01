"""
URL configuration for vault project.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from vault.views import health_check

admin.site.site_header = "Vault Admin"
admin.site.index_title = "Vault"
admin.site.site_title = "Admin Portal"

accounts_urlpatterns = [
    path("v1/", include("apps.accounts.urls")),
    path("v1/", include("apps.config_manager.urls")),
    path("v1/", include("apps.notifications.urls")),
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("v1/health/", health_check, name="health-check"),
    path("", include(accounts_urlpatterns)),
]

if settings.DEBUG:
    import debug_toolbar

    urlpatterns += [
        path("__debug__/", include(debug_toolbar.urls)),
    ]
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
