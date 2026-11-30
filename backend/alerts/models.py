import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q


class Alert(models.Model):

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        UNDER_REVIEW = "UNDER_REVIEW", "Under Review"
        CONFIRMED = "CONFIRMED", "Confirmed Fraud"
        DISMISSED = "DISMISSED", "Dismissed"

    ALLOWED_TRANSITIONS = {
        Status.OPEN: {Status.UNDER_REVIEW, Status.CONFIRMED, Status.DISMISSED},
        Status.UNDER_REVIEW: {Status.CONFIRMED, Status.DISMISSED},
        Status.CONFIRMED: set(),
        Status.DISMISSED: set(),
    }

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    prediction = models.OneToOneField(
        "predictions.Prediction",
        on_delete=models.PROTECT,
        related_name="alert_details"
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
        db_index=True
    )

    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="assigned_alerts"
    )

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reviewed_alerts"
    )

    review_notes = models.TextField(blank=True)

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    updated_at = models.DateTimeField(auto_now=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["created_at"], name="alert_created_at_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(status__in=["OPEN", "UNDER_REVIEW", "CONFIRMED", "DISMISSED"]),
                name="alert_status_valid",
            ),
        ]

    def can_transition_to(self, target_status):
        return target_status in self.ALLOWED_TRANSITIONS.get(self.status, set())

    def __str__(self):
        return f"Alert {self.id} - {self.status}"


class AlertHistory(models.Model):

    class Action(models.TextChoices):
        CREATED = "CREATED", "Created"
        ASSIGNED = "ASSIGNED", "Assigned"
        STATUS_CHANGED = "STATUS_CHANGED", "Status Changed"
        COMMENT_ADDED = "COMMENT_ADDED", "Comment Added"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    alert = models.ForeignKey(
        Alert,
        on_delete=models.CASCADE,
        related_name="history"
    )

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="alert_actions"
    )

    action = models.CharField(
        max_length=20,
        choices=Action.choices
    )

    previous_status = models.CharField(max_length=20, blank=True)

    new_status = models.CharField(max_length=20, blank=True)

    note = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.alert_id} - {self.action}"
