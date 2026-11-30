from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction as db_transaction
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from alerts.models import Alert
from ml.feature_engineering import transform_transaction
from predictions.models import Prediction
from predictions.services.ml_service import get_risk_engine
from transactions.models import Transaction

User = get_user_model()

NORMAL_TRANSACTION_PAYLOAD = {
    "Time": 56861.0,
    "Amount": 9.65,
    "V1": -1.62092584566987,
    "V2": 1.40842762342447,
    "V3": 0.873390222035702,
    "V4": 0.196512970494324,
    "V5": -0.426807709008778,
    "V6": -0.208300041688428,
    "V7": -0.0895107089302396,
    "V8": 0.767328023110099,
    "V9": -0.446837517644704,
    "V10": -0.859612397734881,
    "V11": -0.740010638105768,
    "V12": 1.0152351995204,
    "V13": 0.880864312033612,
    "V14": 0.226843187595002,
    "V15": -0.321589629072766,
    "V16": -0.531305508824611,
    "V17": 0.604868729337556,
    "V18": -1.03438495129931,
    "V19": 0.0549112897355351,
    "V20": -0.303069235947011,
    "V21": 0.0310904039744986,
    "V22": -0.107317696143827,
    "V23": -0.0947172706147688,
    "V24": 0.143734969063569,
    "V25": -0.127303594736066,
    "V26": 0.211566213063637,
    "V27": -0.545215863714927,
    "V28": -0.0403887145018086,
    "actual_class": 0,
}

FRAUD_TRANSACTION_PAYLOAD = {
    "Time": 50808.0,
    "Amount": 99.99,
    "V1": -9.16978982388629,
    "V2": 7.09219680097303,
    "V3": -12.3540368689178,
    "V4": 4.24306897383907,
    "V5": -7.1764377547738,
    "V6": -3.38661804868541,
    "V7": -8.05801194656602,
    "V8": 6.44290866379074,
    "V9": -2.41298660229065,
    "V10": -6.13490688724113,
    "V11": 2.82667122820047,
    "V12": -6.30984277729399,
    "V13": -0.623002385785158,
    "V14": -7.27986921938704,
    "V15": 0.924233225976226,
    "V16": -4.21553713481175,
    "V17": -7.17167241498026,
    "V18": -2.55033668458713,
    "V19": 0.596364320528384,
    "V20": 0.816651661759946,
    "V21": 0.926156961108813,
    "V22": -0.817706132334589,
    "V23": -0.150434415715838,
    "V24": -0.039383059739641,
    "V25": 0.485639753958673,
    "V26": -0.264324608977439,
    "V27": 1.1596904600617,
    "V28": 0.232758088392131,
    "actual_class": 1,
}


class MLAndPredictionAPITests(APITestCase):
    def setUp(self):
        self.analyst = User.objects.create_user(
            username="analyst",
            email="analyst@fraudshield.local",
            password="StrongPassword123!",
            role=User.Role.ANALYST,
        )
        token_resp = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "analyst", "password": "StrongPassword123!"},
            format="json",
        )
        self.access_token = token_resp.data["access"]

    def _authenticate(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access_token}")

    def test_ml_engine_loads_and_matches_33_features(self):
        engine = get_risk_engine()
        self.assertEqual(len(engine.config["features"]), 33)

        transformed = transform_transaction(FRAUD_TRANSACTION_PAYLOAD)
        self.assertEqual(set(transformed.keys()), set(engine.config["features"]))

        result = engine.predict_with_explanation(transformed, top_n=5)
        self.assertAlmostEqual(result["risk_score"], 95.99, delta=0.05)
        self.assertEqual(result["risk_level"], "CRITICAL")
        self.assertTrue(result["alert"])

    def test_predict_requires_authentication(self):
        response = self.client.post(
            reverse("predict"),
            NORMAL_TRANSACTION_PAYLOAD,
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_predict_normal_transaction_persists_without_alert(self):
        self._authenticate()
        response = self.client.post(
            reverse("predict"),
            NORMAL_TRANSACTION_PAYLOAD,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["prediction"], 0)
        self.assertFalse(response.data["alert"])
        self.assertIsNone(response.data["explanation"])
        self.assertEqual(Transaction.objects.count(), 1)
        self.assertEqual(Prediction.objects.count(), 1)
        self.assertEqual(Alert.objects.count(), 0)

    def test_predict_fraudulent_transaction_creates_shap_explanation_and_alert(self):
        self._authenticate()
        response = self.client.post(
            reverse("predict"),
            FRAUD_TRANSACTION_PAYLOAD,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["prediction"], 1)
        self.assertTrue(response.data["alert"])
        self.assertEqual(response.data["risk_level"], "CRITICAL")
        self.assertAlmostEqual(response.data["risk_score"], 95.99, delta=0.05)

        explanation = response.data["explanation"]
        self.assertIsNotNone(explanation)
        self.assertEqual(explanation["method"], "SHAP")
        self.assertEqual(len(explanation["top_features"]), 5)
        self.assertAlmostEqual(
            explanation["reconstructed_risk_score"],
            response.data["risk_score"],
            delta=0.02,
        )

        self.assertEqual(Transaction.objects.count(), 1)
        self.assertEqual(Prediction.objects.count(), 1)
        self.assertEqual(Alert.objects.count(), 1)

        alert = Alert.objects.first()
        self.assertEqual(alert.status, Alert.Status.OPEN)
        self.assertEqual(str(alert.prediction_id), str(response.data["id"]))

    def test_predict_rejects_invalid_payloads(self):
        self._authenticate()

        missing_v14 = dict(NORMAL_TRANSACTION_PAYLOAD)
        missing_v14.pop("V14")
        resp_missing = self.client.post(reverse("predict"), missing_v14, format="json")
        self.assertEqual(resp_missing.status_code, status.HTTP_400_BAD_REQUEST)

        negative_amount = dict(NORMAL_TRANSACTION_PAYLOAD, Amount=-10.0)
        resp_neg_amount = self.client.post(reverse("predict"), negative_amount, format="json")
        self.assertEqual(resp_neg_amount.status_code, status.HTTP_400_BAD_REQUEST)

        negative_time = dict(NORMAL_TRANSACTION_PAYLOAD, Time=-1.0)
        resp_neg_time = self.client.post(reverse("predict"), negative_time, format="json")
        self.assertEqual(resp_neg_time.status_code, status.HTTP_400_BAD_REQUEST)

        invalid_class = dict(NORMAL_TRANSACTION_PAYLOAD, actual_class=2)
        resp_class = self.client.post(reverse("predict"), invalid_class, format="json")
        self.assertEqual(resp_class.status_code, status.HTTP_400_BAD_REQUEST)

        self.assertEqual(Transaction.objects.count(), 0)
        self.assertEqual(Prediction.objects.count(), 0)
        self.assertEqual(Alert.objects.count(), 0)

    def test_prediction_list_and_detail(self):
        self._authenticate()
        created = self.client.post(
            reverse("predict"),
            FRAUD_TRANSACTION_PAYLOAD,
            format="json",
        )
        pred_id = created.data["id"]

        list_resp = self.client.get(reverse("prediction-list"))
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(list_resp.data["count"], 1)

        detail_resp = self.client.get(
            reverse("prediction-detail", kwargs={"pk": pred_id})
        )
        self.assertEqual(detail_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_resp.data["id"], pred_id)

    def test_database_constraints_enforce_score_and_amount_bounds(self):
        with self.assertRaises(IntegrityError):
            with db_transaction.atomic():
                Transaction.objects.create(
                    time=-10.0,
                    amount=10.0,
                    features={},
                    created_by=self.analyst,
                )

        tx = Transaction.objects.create(
            time=10.0,
            amount=10.0,
            features={},
            created_by=self.analyst,
        )
        with self.assertRaises(IntegrityError):
            with db_transaction.atomic():
                Prediction.objects.create(
                    transaction=tx,
                    fraud_score=1.5,
                    anomaly_score=0.2,
                    risk_score=50.0,
                    risk_level=Prediction.RiskLevel.MEDIUM,
                    prediction=1,
                    alert=True,
                    model_version="1.0.0",
                    decision_threshold=0.476,
                )
