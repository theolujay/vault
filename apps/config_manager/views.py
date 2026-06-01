from rest_framework.permissions import IsAdminUser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.config_manager.models import Configuration
from apps.config_manager.serializers import ConfigurationSerializer


class ConfigurationView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request: Request) -> Response:
        config = Configuration.get_config()
        serializer = ConfigurationSerializer(config)
        return Response(serializer.data)

    def put(self, request: Request) -> Response:
        config = Configuration.get_config()
        serializer = ConfigurationSerializer(config, data=request.data, partial=False)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def patch(self, request: Request) -> Response:
        config = Configuration.get_config()
        serializer = ConfigurationSerializer(config, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
