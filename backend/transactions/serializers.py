from rest_framework import serializers

from .models import ImportBatch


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
