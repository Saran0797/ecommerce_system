from django.db import connection
from django.core.cache import cache
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthCheckAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        database_status = "ok"
        cache_status = "ok"

        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except Exception:
            database_status = "error"

        try:
            cache.set("health_check", "ok", timeout=10)
            cache.get("health_check")
        except Exception:
            cache_status = "error"

        overall_status = (
            "ok"
            if database_status == "ok" and cache_status == "ok"
            else "degraded"
        )

        return Response({
            "status": overall_status,
            "database": database_status,
            "cache": cache_status,
        })