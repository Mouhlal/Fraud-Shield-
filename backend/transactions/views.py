from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAnalystOrAdmin

from .models import ImportBatch
from .serializers import (
    CSVImportUploadSerializer,
    ImportBatchDetailSerializer,
    ImportBatchSerializer,
)
from .services import CSVValidationError, import_csv_transactions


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
    queryset = ImportBatch.objects.select_related("uploaded_by").all()
    serializer_class = ImportBatchSerializer
    permission_classes = [IsAnalystOrAdmin]


class ImportBatchDetailView(RetrieveAPIView):
    queryset = ImportBatch.objects.select_related("uploaded_by").all()
    serializer_class = ImportBatchDetailSerializer
    permission_classes = [IsAnalystOrAdmin]
