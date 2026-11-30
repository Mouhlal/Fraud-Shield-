from django.urls import path

from .views import DashboardOverviewView, ModelMetricsView

urlpatterns = [
    path("overview/", DashboardOverviewView.as_view(), name="dashboard-overview"),
    path("model-metrics/", ModelMetricsView.as_view(), name="dashboard-model-metrics"),
]
