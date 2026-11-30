import csv
from datetime import datetime, time as dt_time
from decimal import Decimal, InvalidOperation

from django.db.models import OuterRef, Q, Subquery
from django.http import HttpResponse
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import ListAPIView, RetrieveAPIView, get_object_or_404
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAnalystOrAdmin
from predictions.models import Prediction

from .models import ImportBatch, Transaction
from .serializers import (
    CSVImportUploadSerializer,
    ImportBatchDetailSerializer,
    ImportBatchSerializer,
    TransactionDetailSerializer,
    TransactionListSerializer,
    TransactionPredictionDetailSerializer,
)
from .services import CSVValidationError, import_csv_transactions

ALLOWED_TRANSACTION_ORDERINGS = {
    "created_at",
    "-created_at",
    "amount",
    "-amount",
    "time",
    "-time",
    "latest_risk_score",
    "-latest_risk_score",
}


def _parse_decimal_param(value, param_name):
    try:
        return Decimal(value)
    except (InvalidOperation, TypeError) as exc:
        raise ValidationError({param_name: f"Invalid numeric value '{value}'."}) from exc


def _parse_date_or_datetime_param(value, param_name, end_of_day=False):
    parsed_date = parse_date(value)
    if parsed_date is not None:
        boundary = dt_time.max if end_of_day else dt_time.min
        dt = datetime.combine(parsed_date, boundary)
        return timezone.make_aware(dt, timezone.get_current_timezone())

    dt = parse_datetime(value)
    if dt is not None:
        if timezone.is_naive(dt):
            dt = timezone.make_aware(dt, timezone.get_current_timezone())
        return dt

    raise ValidationError({
        param_name: f"Invalid date/datetime format '{value}'. Use ISO-8601 or YYYY-MM-DD."
    })


def filter_transactions_queryset(request, base_queryset):
    params = request.query_params
    queryset = base_queryset

    search = params.get("search", "").strip()
    if search:
        queryset = queryset.filter(
            Q(id__icontains=search)
            | Q(batch__file_name__icontains=search)
            | Q(created_by__username__icontains=search)
        )

    min_amount = params.get("min_amount")
    if min_amount not in (None, ""):
        queryset = queryset.filter(
            amount__gte=_parse_decimal_param(min_amount, "min_amount")
        )

    max_amount = params.get("max_amount")
    if max_amount not in (None, ""):
        queryset = queryset.filter(
            amount__lte=_parse_decimal_param(max_amount, "max_amount")
        )

    created_after = params.get("created_after")
    if created_after not in (None, ""):
        queryset = queryset.filter(
            created_at__gte=_parse_date_or_datetime_param(created_after, "created_after")
        )

    created_before = params.get("created_before")
    if created_before not in (None, ""):
        queryset = queryset.filter(
            created_at__lte=_parse_date_or_datetime_param(
                created_before, "created_before", end_of_day=True
            )
        )

    risk_level = params.get("risk_level")
    if risk_level not in (None, ""):
        risk_level_upper = risk_level.strip().upper()
        if risk_level_upper not in Prediction.RiskLevel.values:
            raise ValidationError({
                "risk_level": f"Invalid risk_level. Choices: {', '.join(Prediction.RiskLevel.values)}"
            })
        queryset = queryset.filter(latest_risk_level=risk_level_upper)

    prediction_param = params.get("prediction")
    if prediction_param not in (None, ""):
        if prediction_param not in ("0", "1"):
            raise ValidationError({"prediction": "Prediction filter must be 0 or 1."})
        queryset = queryset.filter(latest_prediction_label=int(prediction_param))

    batch_id = params.get("batch")
    if batch_id not in (None, ""):
        queryset = queryset.filter(batch_id=batch_id)

    ordering = params.get("ordering", "-created_at").strip()
    if ordering not in ALLOWED_TRANSACTION_ORDERINGS:
        raise ValidationError({
            "ordering": f"Unsupported ordering '{ordering}'."
        })
    return queryset.order_by(ordering)


def _base_transaction_queryset():
    latest_prediction_qs = Prediction.objects.filter(
        transaction=OuterRef("pk")
    ).order_by("-created_at")

    return (
        Transaction.objects.select_related("created_by", "batch")
        .prefetch_related("predictions__alert_details")
        .annotate(
            latest_risk_level=Subquery(latest_prediction_qs.values("risk_level")[:1]),
            latest_prediction_label=Subquery(latest_prediction_qs.values("prediction")[:1]),
            latest_risk_score=Subquery(latest_prediction_qs.values("risk_score")[:1]),
        )
    )


class CSVImportView(APIView):
    permission_classes = [IsAnalystOrAdmin]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        request=CSVImportUploadSerializer,
        responses={201: ImportBatchDetailSerializer},
    )
    def post(self, request):
        upload_serializer = CSVImportUploadSerializer(data=request.data)
        upload_serializer.is_valid(raise_exception=True)

        uploaded_file = upload_serializer.validated_data["file"]
        try:
            batch = import_csv_transactions(uploaded_file, request.user)
        except CSVValidationError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            ImportBatchDetailSerializer(batch).data,
            status=status.HTTP_201_CREATED,
        )


class ImportBatchListView(ListAPIView):
    serializer_class = ImportBatchSerializer
    permission_classes = [IsAnalystOrAdmin]

    def get_queryset(self):
        queryset = ImportBatch.objects.select_related("uploaded_by").all()
        status_filter = self.request.query_params.get("status")
        if status_filter not in (None, ""):
            status_upper = status_filter.strip().upper()
            if status_upper not in ImportBatch.Status.values:
                raise ValidationError({
                    "status": f"Invalid status. Choices: {', '.join(ImportBatch.Status.values)}"
                })
            queryset = queryset.filter(status=status_upper)
        return queryset


class ImportBatchDetailView(RetrieveAPIView):
    queryset = ImportBatch.objects.select_related("uploaded_by").all()
    serializer_class = ImportBatchDetailSerializer
    permission_classes = [IsAnalystOrAdmin]


class TransactionListView(ListAPIView):
    serializer_class = TransactionListSerializer
    permission_classes = [IsAnalystOrAdmin]

    @extend_schema(
        parameters=[
            OpenApiParameter("search", OpenApiTypes.STR, description="Search by transaction ID, batch filename, or username"),
            OpenApiParameter("min_amount", OpenApiTypes.DECIMAL, description="Minimum transaction amount"),
            OpenApiParameter("max_amount", OpenApiTypes.DECIMAL, description="Maximum transaction amount"),
            OpenApiParameter("created_after", OpenApiTypes.STR, description="ISO datetime or YYYY-MM-DD"),
            OpenApiParameter("created_before", OpenApiTypes.STR, description="ISO datetime or YYYY-MM-DD"),
            OpenApiParameter("risk_level", OpenApiTypes.STR, description="LOW, MEDIUM, HIGH, or CRITICAL"),
            OpenApiParameter("prediction", OpenApiTypes.INT, description="0 (Normal) or 1 (Suspected Fraud)"),
            OpenApiParameter("batch", OpenApiTypes.UUID, description="Filter by ImportBatch UUID"),
            OpenApiParameter("ordering", OpenApiTypes.STR, description="Ordering field"),
        ]
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return filter_transactions_queryset(self.request, _base_transaction_queryset())


class TransactionDetailView(RetrieveAPIView):
    serializer_class = TransactionDetailSerializer
    permission_classes = [IsAnalystOrAdmin]

    def get_queryset(self):
        return Transaction.objects.select_related("created_by", "batch").prefetch_related(
            "predictions__alert_details"
        )


class TransactionPredictionHistoryView(ListAPIView):
    serializer_class = TransactionPredictionDetailSerializer
    permission_classes = [IsAnalystOrAdmin]

    def get_queryset(self):
        transaction = get_object_or_404(Transaction, pk=self.kwargs["pk"])
        return (
            Prediction.objects.filter(transaction=transaction)
            .select_related("alert_details")
            .order_by("-created_at")
        )


class TransactionExportCSVView(APIView):
    permission_classes = [IsAnalystOrAdmin]

    @extend_schema(responses={(200, "text/csv"): OpenApiTypes.BINARY})
    def get(self, request):
        queryset = filter_transactions_queryset(self.request, _base_transaction_queryset())[:5000]

        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="fraudshield_transactions.csv"'

        writer = csv.writer(response)
        writer.writerow([
            "transaction_id",
            "created_at",
            "time",
            "amount",
            "actual_class",
            "risk_score",
            "risk_level",
            "fraud_score",
            "anomaly_score",
            "prediction",
            "alert_status",
            "batch_file_name",
            "created_by",
        ])

        for tx in queryset:
            preds = list(tx.predictions.all())
            latest = preds[0] if preds else None
            alert_obj = getattr(latest, "alert_details", None) if latest else None
            writer.writerow([
                str(tx.id),
                tx.created_at.isoformat(),
                tx.time,
                str(tx.amount),
                tx.actual_class if tx.actual_class is not None else "",
                latest.risk_score if latest else "",
                latest.risk_level if latest else "",
                latest.fraud_score if latest else "",
                latest.anomaly_score if latest else "",
                latest.prediction if latest else "",
                alert_obj.status if alert_obj else "",
                tx.batch.file_name if tx.batch else "",
                tx.created_by.username,
            ])

        return response
