from django.urls import path

from .views import (
    AlertDetailView,
    AlertHistoryListView,
    AlertListView,
    AlertReviewView,
)

urlpatterns = [
    path("", AlertListView.as_view(), name="alert-list"),
    path("<uuid:pk>/", AlertDetailView.as_view(), name="alert-detail"),
    path("<uuid:pk>/review/", AlertReviewView.as_view(), name="alert-review"),
    path("<uuid:pk>/history/", AlertHistoryListView.as_view(), name="alert-history"),
]
