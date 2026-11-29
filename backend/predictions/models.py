import uuid

from django.db import models
from django.core.validators import (
    MinValueValidator,
    MaxValueValidator
)


class Prediction(models.Model):

    class RiskLevel(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        CRITICAL = "CRITICAL", "Critical"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    transaction = models.ForeignKey(
        "transactions.Transaction",
        on_delete=models.PROTECT,
        related_name="predictions"
    )

    fraud_score = models.FloatField(
        validators=[
            MinValueValidator(0),
            MaxValueValidator(1)
        ]
    )

    anomaly_score = models.FloatField(
        validators=[
            MinValueValidator(0),
            MaxValueValidator(1)
        ]
    )

    risk_score = models.FloatField(
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100)
        ]
    )

    risk_level = models.CharField(
        max_length=10,
        choices=RiskLevel.choices,
        db_index=True
    )

    prediction = models.PositiveSmallIntegerField(
        choices=[
            (0, "Normal"),
            (1, "Suspected Fraud")
        ]
    )

    alert = models.BooleanField(default=False)

    model_version = models.CharField(max_length=30)

    decision_threshold = models.FloatField(
        validators=[
            MinValueValidator(0),
            MaxValueValidator(1)
        ]
    )

    explanation = models.JSONField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.transaction_id} - {self.risk_score}"