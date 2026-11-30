import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class ImportBatch(models.Model):

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PROCESSING = "PROCESSING", "Processing"
        COMPLETED = "COMPLETED", "Completed"
        PARTIAL = "PARTIAL", "Partially Completed"
        FAILED = "FAILED", "Failed"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    file_name = models.CharField(max_length=255)

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="imports"
    )

    total_rows = models.PositiveIntegerField(default=0)

    processed_rows = models.PositiveIntegerField(default=0)

    rejected_rows = models.PositiveIntegerField(default=0)

    alerts_created = models.PositiveIntegerField(default=0)

    rejected_details = models.JSONField(default=list, blank=True)

    error_message = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )

    completed_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.file_name


class Transaction(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    time = models.FloatField(
        validators=[MinValueValidator(0)]
    )

    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    features = models.JSONField(default=dict)

    actual_class = models.PositiveSmallIntegerField(
        choices=[
            (0, "Normal"),
            (1, "Fraud")
        ],
        null=True,
        blank=True
    )

    batch = models.ForeignKey(
        ImportBatch,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="transactions"
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="transactions"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["created_at"], name="tx_created_at_idx"),
            models.Index(fields=["amount"], name="tx_amount_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(time__gte=0),
                name="tx_time_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(amount__gte=0),
                name="tx_amount_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(actual_class__in=[0, 1]) | Q(actual_class__isnull=True),
                name="tx_actual_class_valid",
            ),
        ]

    def __str__(self):
        return str(self.id)
