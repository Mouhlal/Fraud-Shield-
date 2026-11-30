from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from predictions.models import Prediction

from .models import ImportBatch, Transaction


class CSVImportUploadSerializer(serializers.Serializer):
    file = serializers.FileField()


class ImportBatchSerializer(serializers.ModelSerializer):
    uploaded_by_username = serializers.CharField(
        source="uploaded_by.username",
        read_only=True,
    )

    class Meta:
        model = ImportBatch
        fields = [
            "id",
            "file_name",
            "uploaded_by",
            "uploaded_by_username",
            "total_rows",
            "processed_rows",
            "rejected_rows",
            "alerts_created",
            "status",
            "error_message",
            "completed_at",
            "created_at",
        ]
        read_only_fields = fields


class ImportBatchDetailSerializer(ImportBatchSerializer):
    class Meta(ImportBatchSerializer.Meta):
        fields = ImportBatchSerializer.Meta.fields + ["rejected_details"]
        read_only_fields = fields


class PredictionSummarySerializer(serializers.ModelSerializer):
    alert_id = serializers.SerializerMethodField()
    alert_status = serializers.SerializerMethodField()

    class Meta:
        model = Prediction
        fields = [
            "id",
            "fraud_score",
            "anomaly_score",
            "risk_score",
            "risk_level",
            "prediction",
            "alert",
            "alert_id",
            "alert_status",
            "model_version",
            "decision_threshold",
            "created_at",
        ]
        read_only_fields = fields

    def get_alert_id(self, obj) -> str | None:
        alert_obj = getattr(obj, "alert_details", None)
        return str(alert_obj.id) if alert_obj else None

    def get_alert_status(self, obj) -> str | None:
        alert_obj = getattr(obj, "alert_details", None)
        return alert_obj.status if alert_obj else None


class TransactionListSerializer(serializers.ModelSerializer):
    created_by_username = serializers.CharField(
        source="created_by.username",
        read_only=True,
    )
    batch_file_name = serializers.CharField(
        source="batch.file_name",
        read_only=True,
        default=None,
    )
    latest_prediction = serializers.SerializerMethodField()

    class Meta:
        model = Transaction
        fields = [
            "id",
            "time",
            "amount",
            "actual_class",
            "batch",
            "batch_file_name",
            "created_by",
            "created_by_username",
            "created_at",
            "latest_prediction",
        ]
        read_only_fields = fields

    @extend_schema_field(PredictionSummarySerializer(allow_null=True))
    def get_latest_prediction(self, obj):
        # Use prefetched predictions ordered by -created_at (Meta.ordering)
        predictions = list(obj.predictions.all())
        if not predictions:
            return None
        return PredictionSummarySerializer(predictions[0]).data


class TransactionPredictionDetailSerializer(PredictionSummarySerializer):
    class Meta(PredictionSummarySerializer.Meta):
        fields = PredictionSummarySerializer.Meta.fields + ["explanation"]
        read_only_fields = fields


class TransactionDetailSerializer(TransactionListSerializer):
    predictions = TransactionPredictionDetailSerializer(many=True, read_only=True)

    class Meta(TransactionListSerializer.Meta):
        fields = TransactionListSerializer.Meta.fields + ["features", "predictions"]
        read_only_fields = fields
