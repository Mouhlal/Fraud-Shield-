from django.contrib import admin
from .models import Prediction


@admin.register(Prediction)
class PredictionAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "risk_score",
        "risk_level",
        "prediction",
        "model_version",
        "created_at"
    )

    list_filter = (
        "risk_level",
        "prediction",
        "model_version"
    )