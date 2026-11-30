from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAnalystOrAdmin

from .services import build_dashboard_overview, get_static_model_metrics


class DashboardOverviewView(APIView):
    permission_classes = [IsAnalystOrAdmin]

    @extend_schema(
        parameters=[
            OpenApiParameter(
                "days",
                OpenApiTypes.INT,
                description="Number of days for trend series (1-365, default 30)",
            )
        ],
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request):
        days_raw = request.query_params.get("days", "30")
        try:
            days = int(days_raw)
        except (ValueError, TypeError) as exc:
            raise ValidationError({"days": "days must be an integer."}) from exc

        if not (1 <= days <= 365):
            raise ValidationError({"days": "days must be between 1 and 365."})

        return Response(build_dashboard_overview(days=days))


class ModelMetricsView(APIView):
    permission_classes = [IsAnalystOrAdmin]

    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        return Response(get_static_model_metrics())
