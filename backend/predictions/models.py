import uuid

from django.db import models
from django.db.models import Q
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
        indexes = [
            models.Index(fields=["created_at"], name="pred_created_at_idx"),
            models.Index(fields=["prediction", "risk_level"], name="pred_label_level_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(fraud_score__gte=0, fraud_score__lte=1),
                name="pred_fraud_score_range",
            ),
            models.CheckConstraint(
                condition=Q(anomaly_score__gte=0, anomaly_score__lte=1),
                name="pred_anomaly_score_range",
            ),
            models.CheckConstraint(
                condition=Q(risk_score__gte=0, risk_score__lte=100),
                name="pred_risk_score_range",
            ),
            models.CheckConstraint(
                condition=Q(decision_threshold__gte=0, decision_threshold__lte=1),
                name="pred_threshold_range",
            ),
            models.CheckConstraint(
                condition=Q(prediction__in=[0, 1]),
                name="pred_label_valid",
            ),
            models.CheckConstraint(
                condition=Q(risk_level__in=["LOW", "MEDIUM", "HIGH", "CRITICAL"]),
                name="pred_risk_level_valid",
            ),
        ]

    def __str__(self):
        return f"{self.transaction_id} - {self.risk_score}"