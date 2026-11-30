from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from alerts.models import Alert
from predictions.tests import FRAUD_TRANSACTION_PAYLOAD, NORMAL_TRANSACTION_PAYLOAD
from transactions.tests import _build_csv_bytes, _payload_to_row

User = get_user_model()


class DashboardAnalyticsAPITests(APITestCase):
    def setUp(self):
        self.analyst = User.objects.create_user(
            username="dash_analyst",
            email="dash_analyst@fraudshield.local",
            password="StrongPassword123!",
            role=User.Role.ANALYST,
        )
        token_resp = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "dash_analyst", "password": "StrongPassword123!"},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")

    def test_dashboard_requires_authentication(self):
        self.client.credentials()
        self.assertEqual(
            self.client.get(reverse("dashboard-overview")).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.get(reverse("dashboard-model-metrics")).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_dashboard_overview_empty_state(self):
        resp = self.client.get(reverse("dashboard-overview"))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["kpis"]["total_transactions"], 0)
        self.assertEqual(resp.data["kpis"]["suspicious_rate"], 0.0)
        self.assertEqual(resp.data["kpis"]["confirmed_frauds"], 0)
        self.assertEqual(resp.data["model_evaluation_metrics"]["evaluation_scope"], "offline_test_set")

    def test_dashboard_overview_aggregates_operational_and_confirmed_metrics(self):
        csv_bytes = _build_csv_bytes([
            _payload_to_row(NORMAL_TRANSACTION_PAYLOAD, 0),
            _payload_to_row(FRAUD_TRANSACTION_PAYLOAD, 1),
        ])
        upload = SimpleUploadedFile("dash.csv", csv_bytes, content_type="text/csv")
        import_resp = self.client.post(reverse("transaction-csv-import"), {"file": upload}, format="multipart")
        self.assertEqual(import_resp.status_code, status.HTTP_201_CREATED)

        # Before analyst confirmation, confirmed_frauds must remain 0
        before_resp = self.client.get(reverse("dashboard-overview"))
        self.assertEqual(before_resp.status_code, status.HTTP_200_OK)
        kpis = before_resp.data["kpis"]
        self.assertEqual(kpis["total_transactions"], 2)
        self.assertAlmostEqual(kpis["total_recorded_amount"], 109.64, places=2)
        self.assertEqual(kpis["suspicious_transactions"], 1)
        self.assertEqual(kpis["confirmed_frauds"], 0)
        self.assertEqual(kpis["suspicious_rate"], 50.0)
        self.assertEqual(kpis["open_alerts"], 1)
        self.assertEqual(kpis["critical_alerts"], 1)
        self.assertGreater(kpis["average_risk_score"], 40.0)

        self.assertEqual(before_resp.data["risk_distribution"]["CRITICAL"], 1)
        self.assertEqual(before_resp.data["risk_distribution"]["LOW"], 1)
        self.assertEqual(before_resp.data["alert_status_distribution"]["OPEN"], 1)
        self.assertEqual(len(before_resp.data["transaction_trends"]), 1)
        self.assertEqual(len(before_resp.data["alert_trends"]), 1)
        self.assertEqual(len(before_resp.data["recent_transactions"]), 2)
        self.assertEqual(len(before_resp.data["recent_alerts"]), 1)
        self.assertEqual(len(before_resp.data["recent_imports"]), 1)
        self.assertGreater(len(before_resp.data["top_shap_features"]["operational_top_contributors"]), 0)
        self.assertEqual(len(before_resp.data["top_shap_features"]["global_test_importance"]), 10)

        # Confirm alert -> confirmed_frauds increments to 1 and open_alerts drops to 0
        alert = Alert.objects.first()
        self.client.patch(
            reverse("alert-detail", kwargs={"pk": str(alert.id)}),
            {"status": Alert.Status.CONFIRMED, "review_notes": "Verified fraud."},
            format="json",
        )
        after_resp = self.client.get(reverse("dashboard-overview"))
        self.assertEqual(after_resp.data["kpis"]["confirmed_frauds"], 1)
        self.assertEqual(after_resp.data["kpis"]["open_alerts"], 0)

    def test_dashboard_invalid_days_param_returns_400(self):
        self.assertEqual(
            self.client.get(reverse("dashboard-overview"), {"days": "0"}).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            self.client.get(reverse("dashboard-overview"), {"days": "abc"}).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_model_metrics_endpoint_returns_offline_evaluation_artifacts(self):
        resp = self.client.get(reverse("dashboard-model-metrics"))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["evaluation_scope"], "offline_test_set")
        self.assertEqual(resp.data["risk_config"]["model"], "Random Forest")
        self.assertAlmostEqual(resp.data["final_test_metrics"]["precision"], 0.8235, delta=0.001)
        self.assertAlmostEqual(resp.data["final_test_metrics"]["roc_auc"], 0.9729, delta=0.001)
        self.assertEqual(len(resp.data["supervised_comparison"]), 3)
        self.assertEqual(len(resp.data["shap_feature_importance"]), 33)
