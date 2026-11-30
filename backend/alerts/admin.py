from django.contrib import admin
from .models import Alert, AlertHistory


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "status",
        "assigned_to",
        "reviewed_by",
        "reviewed_at",
        "created_at",
    )

    list_filter = ("status", "created_at")
    search_fields = ("id", "review_notes")


@admin.register(AlertHistory)
class AlertHistoryAdmin(admin.ModelAdmin):

    list_display = (
        "alert",
        "action",
        "actor",
        "previous_status",
        "new_status",
        "created_at",
    )

    list_filter = ("action", "created_at")
