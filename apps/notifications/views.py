from rest_framework.permissions import IsAdminUser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.notifications.models import NotificationConfig
from apps.notifications.serializers import NotificationConfigSerializer


class NotificationConfigList(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request: Request) -> Response:
        configs = NotificationConfig.objects.all()
        serializer = NotificationConfigSerializer(configs, many=True)
        return Response(serializer.data)

    def put(self, request: Request) -> Response:
        serializer = NotificationConfigSerializer(data=request.data, many=True)
        serializer.is_valid(raise_exception=True)
        for item in serializer.validated_data:
            NotificationConfig.objects.update_or_create(
                notification_type=item["notification_type"],
                defaults=item,
            )
        configs = NotificationConfig.objects.all()
        result = NotificationConfigSerializer(configs, many=True)
        return Response(result.data)
