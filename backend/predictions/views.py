from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAnalystOrAdmin

from .models import Prediction
from .serializers import (
    PredictionInputSerializer,
    PredictionSerializer,
)
from .services.prediction_service import process_transaction


class PredictView(APIView):

    permission_classes = [IsAnalystOrAdmin]

    @extend_schema(
        request=PredictionInputSerializer,
        responses={201: PredictionSerializer}
    )
    def post(self, request):

        serializer = PredictionInputSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        prediction = process_transaction(
            data=serializer.validated_data,
            user=request.user
        )

        return Response(
            PredictionSerializer(prediction).data,
            status=status.HTTP_201_CREATED
        )


class PredictionListView(ListAPIView):

    serializer_class = PredictionSerializer
    permission_classes = [IsAnalystOrAdmin]

    def get_queryset(self):
        queryset = Prediction.objects.select_related("transaction").all()
        params = self.request.query_params

        risk_level = params.get("risk_level")
        if risk_level not in (None, ""):
            risk_upper = risk_level.strip().upper()
            if risk_upper not in Prediction.RiskLevel.values:
                raise ValidationError({"risk_level": "Invalid risk_level."})
            queryset = queryset.filter(risk_level=risk_upper)

        prediction_val = params.get("prediction")
        if prediction_val not in (None, ""):
            if prediction_val not in ("0", "1"):
                raise ValidationError({"prediction": "Prediction must be 0 or 1."})
            queryset = queryset.filter(prediction=int(prediction_val))

        transaction_id = params.get("transaction")
        if transaction_id not in (None, ""):
            queryset = queryset.filter(transaction_id=transaction_id)

        return queryset


class PredictionDetailView(RetrieveAPIView):

    queryset = Prediction.objects.select_related("transaction").all()

    serializer_class = PredictionSerializer

    permission_classes = [IsAnalystOrAdmin]
