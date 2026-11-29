from django.urls import path

from .views import (
    PredictView,
    PredictionListView,
    PredictionDetailView
)


urlpatterns = [

    path(
        "predict/",
        PredictView.as_view(),
        name="predict"
    ),

    path(
        "",
        PredictionListView.as_view(),
        name="prediction-list"
    ),

    path(
        "<uuid:pk>/",
        PredictionDetailView.as_view(),
        name="prediction-detail"
    )
]