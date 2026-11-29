from rest_framework import status
from rest_framework.views import APIView
from rest_framework.generics import (
    ListAPIView,
    RetrieveAPIView
)
from rest_framework.response import Response

from drf_spectacular.utils import extend_schema

from accounts.permissions import IsAnalystOrAdmin

from .models import Prediction
from .serializers import (
    PredictionInputSerializer,
    PredictionSerializer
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

    queryset = Prediction.objects.all()

    serializer_class = PredictionSerializer

    permission_classes = [IsAnalystOrAdmin]


class PredictionDetailView(RetrieveAPIView):

    queryset = Prediction.objects.all()

    serializer_class = PredictionSerializer

    permission_classes = [IsAnalystOrAdmin]