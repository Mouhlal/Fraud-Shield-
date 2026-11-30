import logging

from django.contrib.auth import get_user_model
from django.db import transaction as db_transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from alerts.models import Alert, AlertHistory

logger = logging.getLogger(__name__)
User = get_user_model()


def update_alert_review(
    alert_id,
    actor,
    target_status=None,
    review_notes=None,
    assigned_to=None,
    assigned_to_provided=False,
):
    """Apply controlled human-in-the-loop review updates and log alert history."""
    with db_transaction.atomic():
        alert = (
            Alert.objects.select_for_update()
            .select_related(
                "prediction",
                "prediction__transaction",
                "assigned_to",
                "reviewed_by",
            )
            .get(pk=alert_id)
        )

        updated_fields = set()

        if assigned_to_provided:
            if assigned_to is None:
                if alert.assigned_to is not None:
                    alert.assigned_to = None
                    updated_fields.add("assigned_to")
                    AlertHistory.objects.create(
                        alert=alert,
                        actor=actor,
                        action=AlertHistory.Action.ASSIGNED,
                        previous_status=alert.status,
                        new_status=alert.status,
                        note="Alert unassigned.",
                    )
            else:
                if not assigned_to.is_active:
                    raise ValidationError({
                        "assigned_to": "Cannot assign alert to an inactive user."
                    })
                if alert.assigned_to_id != assigned_to.id:
                    alert.assigned_to = assigned_to
                    updated_fields.add("assigned_to")
                    AlertHistory.objects.create(
                        alert=alert,
                        actor=actor,
                        action=AlertHistory.Action.ASSIGNED,
                        previous_status=alert.status,
                        new_status=alert.status,
                        note=f"Assigned to {assigned_to.username}.",
                    )

        cleaned_notes = review_notes.strip() if isinstance(review_notes, str) else None

        if target_status is not None:
            if target_status not in Alert.Status.values:
                raise ValidationError({
                    "status": f"Invalid status '{target_status}'."
                })

            if target_status == alert.status:
                raise ValidationError({
                    "status": f"Alert is already in status '{alert.status}'."
                })

            if not alert.can_transition_to(target_status):
                raise ValidationError({
                    "status": (
                        f"Transition from '{alert.status}' to '{target_status}' is not allowed."
                    )
                })

            previous_status = alert.status
            alert.status = target_status
            alert.reviewed_by = actor
            alert.reviewed_at = timezone.now()
            updated_fields.update({"status", "reviewed_by", "reviewed_at"})

            if cleaned_notes:
                alert.review_notes = cleaned_notes
                updated_fields.add("review_notes")

            AlertHistory.objects.create(
                alert=alert,
                actor=actor,
                action=AlertHistory.Action.STATUS_CHANGED,
                previous_status=previous_status,
                new_status=target_status,
                note=cleaned_notes or f"Status changed from {previous_status} to {target_status}.",
            )
            logger.info(
                "Alert %s transitioned %s -> %s by %s",
                alert.id,
                previous_status,
                target_status,
                actor.username,
            )

        elif cleaned_notes is not None and cleaned_notes != "":
            alert.review_notes = cleaned_notes
            alert.reviewed_by = actor
            alert.reviewed_at = timezone.now()
            updated_fields.update({"review_notes", "reviewed_by", "reviewed_at"})

            AlertHistory.objects.create(
                alert=alert,
                actor=actor,
                action=AlertHistory.Action.COMMENT_ADDED,
                previous_status=alert.status,
                new_status=alert.status,
                note=cleaned_notes,
            )

        if not updated_fields:
            raise ValidationError({
                "detail": "Provide a valid status transition, review_notes, or assigned_to update."
            })

        updated_fields.add("updated_at")
        alert.save(update_fields=list(updated_fields))

    return alert
