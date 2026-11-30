from django.urls import path

from .views import (
    CSVImportView,
    ImportBatchDetailView,
    ImportBatchListView,
    TransactionDetailView,
    TransactionExportCSVView,
    TransactionListView,
    TransactionPredictionHistoryView,
)

urlpatterns = [
    path("", TransactionListView.as_view(), name="transaction-list"),
    path("export/", TransactionExportCSVView.as_view(), name="transaction-export"),
    path("import/", CSVImportView.as_view(), name="transaction-csv-import"),
    path("imports/", ImportBatchListView.as_view(), name="import-batch-list"),
    path(
        "imports/<uuid:pk>/",
        ImportBatchDetailView.as_view(),
        name="import-batch-detail",
    ),
    path("<uuid:pk>/", TransactionDetailView.as_view(), name="transaction-detail"),
    path(
        "<uuid:pk>/predictions/",
        TransactionPredictionHistoryView.as_view(),
        name="transaction-predictions",
    ),
]
