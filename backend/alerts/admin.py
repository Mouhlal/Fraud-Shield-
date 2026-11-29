from django.contrib import admin
from .models import Alert


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "status",
        "reviewed_by",
        "created_at"
    )

    list_filter = ("status",)