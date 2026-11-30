from django.contrib import admin
from django.urls import path, include
from rest_framework.decorators import (
    api_view,
    permission_classes
)

from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView
)

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView
)


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):

    return Response({
        "status": "ok",
        "service": "FraudShield API",
        "version": "1.0.0"
    })


urlpatterns = [

    path("admin/", admin.site.urls),

    path("api/health/", health_check),

    path(
        "api/auth/token/",
        TokenObtainPairView.as_view(),
        name="token_obtain_pair"
    ),

    path(
        "api/auth/token/refresh/",
        TokenRefreshView.as_view(),
        name="token_refresh"
    ),

    path(
        "api/schema/",
        SpectacularAPIView.as_view(),
        name="schema"
    ),

    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(
            url_name="schema"
        ),
        name="swagger-ui"
    ),
    path("api/auth/", include("accounts.urls")),
    path("api/predictions/", include("predictions.urls")),
    path("api/transactions/", include("transactions.urls")),
    path("api/alerts/", include("alerts.urls")),
    path("api/dashboard/", include("dashboard.urls")),
]