from django.db.models import Q
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import ListAPIView, RetrieveAPIView, get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAnalystOrAdmin
from predictions.models import Prediction

from .models import Alert, AlertHistory
from .serializers import (
    AlertDetailSerializer,
    AlertHistorySerializer,
    AlertListSerializer,
    AlertUpdateSerializer,
)
from .services import update_alert_review

ALLOWED_ALERT_ORDERINGS = {
    "created_at",
    "-created_at",
    "updated_at",
    "-updated_at",
    "prediction__risk_score",
    "-prediction__risk_score",
}


def _base_alert_queryset():
    return Alert.objects.select_related(
        "prediction",
        "prediction__transaction",
        "assigned_to",
        "reviewed_by",
    ).prefetch_related("history__actor")


class AlertListView(ListAPIView):
    serializer_class = AlertListSerializer
    permission_classes = [IsAnalystOrAdmin]

    @extend_schema(
        parameters=[
            OpenApiParameter("status", OpenApiTypes.STR, description="OPEN, UNDER_REVIEW, CONFIRMED, DISMISSED"),
            OpenApiParameter("risk_level", OpenApiTypes.STR, description="LOW, MEDIUM, HIGH, CRITICAL"),
            OpenApiParameter("assigned_to", OpenApiTypes.STR, description="User ID or 'me' or 'unassigned'"),
            OpenApiParameter("search", OpenApiTypes.STR, description="Search alert ID, transaction ID, notes, or analyst"),
            OpenApiParameter("ordering", OpenApiTypes.STR, description="Ordering field"),
        ]
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        queryset = _base_alert_queryset()
        params = self.request.query_params

        status_param = params.get("status")
        if status_param not in (None, ""):
            status_upper = status_param.strip().upper()
            if status_upper not in Alert.Status.values:
                raise ValidationError({
                    "status": f"Invalid status. Choices: {', '.join(Alert.Status.values)}"
                })
            queryset = queryset.filter(status=status_upper)

        risk_level = params.get("risk_level")
        if risk_level not in (None, ""):
            risk_upper = risk_level.strip().upper()
            if risk_upper not in Prediction.RiskLevel.values:
                raise ValidationError({
                    "risk_level": f"Invalid risk_level. Choices: {', '.join(Prediction.RiskLevel.values)}"
                })
            queryset = queryset.filter(prediction__risk_level=risk_upper)

        assigned_to = params.get("assigned_to")
        if assigned_to not in (None, ""):
            if assigned_to == "me":
                queryset = queryset.filter(assigned_to=self.request.user)
            elif assigned_to == "unassigned":
                queryset = queryset.filter(assigned_to__isnull=True)
            else:
                try:
                    queryset = queryset.filter(assigned_to_id=int(assigned_to))
                except ValueError as exc:
                    raise ValidationError({
                        "assigned_to": "assigned_to must be a user ID, 'me', or 'unassigned'."
                    }) from exc

        search = params.get("search", "").strip()
        if search:
            queryset = queryset.filter(
                Q(id__icontains=search)
                | Q(prediction__transaction_id__icontains=search)
                | Q(review_notes__icontains=search)
                | Q(assigned_to__username__icontains=search)
                | Q(reviewed_by__username__icontains=search)
            )

        ordering = params.get("ordering", "-created_at").strip()
        if ordering not in ALLOWED_ALERT_ORDERINGS:
            raise ValidationError({"ordering": f"Unsupported ordering '{ordering}'."})

        return queryset.order_by(ordering)


class AlertDetailView(RetrieveAPIView):
    queryset = _base_alert_queryset()
    serializer_class = AlertDetailSerializer
    permission_classes = [IsAnalystOrAdmin]

    @extend_schema(
        request=AlertUpdateSerializer,
        responses={200: AlertDetailSerializer},
    )
    def patch(self, request, pk):
        alert = get_object_or_404(Alert, pk=pk)
        serializer = AlertUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        updated_alert = update_alert_review(
            alert_id=alert.id,
            actor=request.user,
            target_status=data.get("status"),
            review_notes=data.get("review_notes"),
            assigned_to=data.get("assigned_to"),
            assigned_to_provided="assigned_to" in data,
        )
        updated_alert = _base_alert_queryset().get(pk=updated_alert.pk)
        return Response(
            AlertDetailSerializer(updated_alert).data,
            status=status.HTTP_200_OK,
        )


class AlertReviewView(APIView):
    permission_classes = [IsAnalystOrAdmin]

    @extend_schema(
        request=AlertUpdateSerializer,
        responses={200: AlertDetailSerializer},
    )
    def post(self, request, pk):
        alert = get_object_or_404(Alert, pk=pk)
        serializer = AlertUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        updated_alert = update_alert_review(
            alert_id=alert.id,
            actor=request.user,
            target_status=data.get("status"),
            review_notes=data.get("review_notes"),
            assigned_to=data.get("assigned_to"),
            assigned_to_provided="assigned_to" in data,
        )
        updated_alert = _base_alert_queryset().get(pk=updated_alert.pk)
        return Response(
            AlertDetailSerializer(updated_alert).data,
            status=status.HTTP_200_OK,
        )


class AlertHistoryListView(ListAPIView):
    serializer_class = AlertHistorySerializer
    permission_classes = [IsAnalystOrAdmin]

    def get_queryset(self):
        alert = get_object_or_404(Alert, pk=self.kwargs["pk"])
        return AlertHistory.objects.filter(alert=alert).select_related("actor")
