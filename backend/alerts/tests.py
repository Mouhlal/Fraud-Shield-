from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from alerts.models import Alert, AlertHistory
from predictions.tests import FRAUD_TRANSACTION_PAYLOAD

User = get_user_model()


class AlertManagementAPITests(APITestCase):
    def setUp(self):
        self.analyst = User.objects.create_user(
            username="alert_analyst",
            email="alert_analyst@fraudshield.local",
            password="StrongPassword123!",
            role=User.Role.ANALYST,
        )
        self.second_analyst = User.objects.create_user(
            username="second_analyst",
            email="second@fraudshield.local",
            password="StrongPassword123!",
            role=User.Role.ANALYST,
        )
        self.inactive_user = User.objects.create_user(
            username="inactive_analyst",
            email="inactive@fraudshield.local",
            password="StrongPassword123!",
            role=User.Role.ANALYST,
            is_active=False,
        )
        token_resp = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "alert_analyst", "password": "StrongPassword123!"},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")

        pred_resp = self.client.post(
            reverse("predict"),
            FRAUD_TRANSACTION_PAYLOAD,
            format="json",
        )
        self.assertEqual(pred_resp.status_code, status.HTTP_201_CREATED)
        self.alert = Alert.objects.get(prediction_id=pred_resp.data["id"])

    def test_alert_starts_open_and_not_auto_confirmed(self):
        self.assertEqual(self.alert.status, Alert.Status.OPEN)
        self.assertIsNone(self.alert.reviewed_by)
        self.assertEqual(self.alert.history.count(), 1)
        self.assertEqual(self.alert.history.first().action, AlertHistory.Action.CREATED)

    def test_alert_list_filters_and_detail_with_shap(self):
        resp = self.client.get(
            reverse("alert-list"),
            {"status": "OPEN", "risk_level": "CRITICAL", "assigned_to": "unassigned"},
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["count"], 1)
        self.assertEqual(resp.data["results"][0]["allowed_transitions"], ["CONFIRMED", "DISMISSED", "UNDER_REVIEW"])

        detail = self.client.get(reverse("alert-detail", kwargs={"pk": str(self.alert.id)}))
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(detail.data["explanation"])
        self.assertIn("V14", detail.data["transaction_features"])
        self.assertEqual(len(detail.data["history"]), 1)

    def test_alert_assignment_comment_and_controlled_workflow(self):
        # Assign to self and move OPEN -> UNDER_REVIEW
        step1 = self.client.patch(
            reverse("alert-detail", kwargs={"pk": str(self.alert.id)}),
            {
                "assigned_to": self.analyst.id,
                "status": Alert.Status.UNDER_REVIEW,
                "review_notes": "Checking cardholder recent activity.",
            },
            format="json",
        )
        self.assertEqual(step1.status_code, status.HTTP_200_OK)
        self.assertEqual(step1.data["status"], Alert.Status.UNDER_REVIEW)
        self.assertEqual(step1.data["assigned_to_username"], "alert_analyst")

        # Filter assigned_to=me
        mine = self.client.get(reverse("alert-list"), {"assigned_to": "me"})
        self.assertEqual(mine.data["count"], 1)

        # Add standalone comment
        comment_resp = self.client.post(
            reverse("alert-review", kwargs={"pk": str(self.alert.id)}),
            {"review_notes": "Cardholder confirmed unauthorized transaction."},
            format="json",
        )
        self.assertEqual(comment_resp.status_code, status.HTTP_200_OK)

        # Confirm fraud (UNDER_REVIEW -> CONFIRMED)
        confirm_resp = self.client.post(
            reverse("alert-review", kwargs={"pk": str(self.alert.id)}),
            {
                "status": Alert.Status.CONFIRMED,
                "review_notes": "Confirmed fraud after customer verification.",
            },
            format="json",
        )
        self.assertEqual(confirm_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(confirm_resp.data["status"], Alert.Status.CONFIRMED)
        self.assertEqual(confirm_resp.data["reviewed_by_username"], "alert_analyst")
        self.assertIsNotNone(confirm_resp.data["reviewed_at"])
        self.assertEqual(confirm_resp.data["allowed_transitions"], [])

        # History endpoint records full audit trail
        history_resp = self.client.get(reverse("alert-history", kwargs={"pk": str(self.alert.id)}))
        self.assertEqual(history_resp.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(history_resp.data["count"], 4)

    def test_inconsistent_alert_transitions_and_inactive_assignment_rejected(self):
        # Assign to inactive user -> 400
        inactive_resp = self.client.patch(
            reverse("alert-detail", kwargs={"pk": str(self.alert.id)}),
            {"assigned_to": self.inactive_user.id},
            format="json",
        )
        self.assertEqual(inactive_resp.status_code, status.HTTP_400_BAD_REQUEST)

        # Same status transition OPEN -> OPEN -> 400
        noop_resp = self.client.patch(
            reverse("alert-detail", kwargs={"pk": str(self.alert.id)}),
            {"status": Alert.Status.OPEN},
            format="json",
        )
        self.assertEqual(noop_resp.status_code, status.HTTP_400_BAD_REQUEST)

        # Dismiss alert OPEN -> DISMISSED
        dismiss_resp = self.client.patch(
            reverse("alert-detail", kwargs={"pk": str(self.alert.id)}),
            {"status": Alert.Status.DISMISSED, "review_notes": "False positive verified."},
            format="json",
        )
        self.assertEqual(dismiss_resp.status_code, status.HTTP_200_OK)

        # Terminal state DISMISSED -> CONFIRMED or OPEN -> 400
        reopen_resp = self.client.patch(
            reverse("alert-detail", kwargs={"pk": str(self.alert.id)}),
            {"status": Alert.Status.CONFIRMED},
            format="json",
        )
        self.assertEqual(reopen_resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_alerts_require_authentication(self):
        self.client.credentials()
        resp = self.client.get(reverse("alert-list"))
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)
