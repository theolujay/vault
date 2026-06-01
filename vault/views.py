from django.conf import settings
from django.db import connection
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET", "HEAD"])
@permission_classes([AllowAny])
def health_check(request):
    result = {"status": "ok"}

    if settings.DATABASES:
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            result["database"] = "ok"
        except Exception as e:
            result["database"] = "error"
            result["status"] = "degraded"

    status_code = (
        status.HTTP_200_OK if result["status"] == "ok"
        else status.HTTP_503_SERVICE_UNAVAILABLE
    )
    return Response(result, status=status_code)
