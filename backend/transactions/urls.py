from django.urls import path

from .views import (
    CSVImportView,
    ImportBatchDetailView,
    ImportBatchListView,
)

urlpatterns = [
    path("import/", CSVImportView.as_view(), name="transaction-csv-import"),
    path("imports/", ImportBatchListView.as_view(), name="import-batch-list"),
    path(
        "imports/<uuid:pk>/",
        ImportBatchDetailView.as_view(),
        name="import-batch-detail",
    ),
]
