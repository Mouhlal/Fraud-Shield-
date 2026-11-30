from django.contrib import admin
from .models import Transaction, ImportBatch


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "amount",
        "actual_class",
        "batch",
        "created_at",
    )

    list_filter = ("actual_class", "created_at")

    search_fields = ("id",)


@admin.register(ImportBatch)
class ImportBatchAdmin(admin.ModelAdmin):

    list_display = (
        "file_name",
        "status",
        "total_rows",
        "processed_rows",
        "rejected_rows",
        "alerts_created",
        "created_at",
        "completed_at",
    )

    list_filter = ("status", "created_at")
    search_fields = ("file_name", "id")
