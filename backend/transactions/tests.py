import csv
import io

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from alerts.models import Alert
from predictions.models import Prediction
from predictions.tests import FRAUD_TRANSACTION_PAYLOAD, NORMAL_TRANSACTION_PAYLOAD
from transactions.models import ImportBatch, Transaction

User = get_user_model()

CSV_HEADERS = ["Time", "Amount", *[f"V{i}" for i in range(1, 29)], "Class"]


def _build_csv_bytes(rows, headers=CSV_HEADERS):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    return buffer.getvalue().encode("utf-8")


def _payload_to_row(payload, class_val=None):
    row = [payload["Time"], payload["Amount"], *[payload[f"V{i}"] for i in range(1, 29)]]
    if class_val is not None:
        row.append(class_val)
    return row


class CSVImportPipelineTests(APITestCase):
    def setUp(self):
        self.analyst = User.objects.create_user(
            username="csv_analyst",
            email="csv_analyst@fraudshield.local",
            password="StrongPassword123!",
            role=User.Role.ANALYST,
        )
        token_resp = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "csv_analyst", "password": "StrongPassword123!"},
            format="json",
        )
        self.access_token = token_resp.data["access"]

    def _authenticate(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access_token}")

    def test_csv_import_requires_authentication(self):
        csv_bytes = _build_csv_bytes([_payload_to_row(NORMAL_TRANSACTION_PAYLOAD, 0)])
        upload = SimpleUploadedFile("sample.csv", csv_bytes, content_type="text/csv")
        resp = self.client.post(reverse("transaction-csv-import"), {"file": upload}, format="multipart")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_csv_import_completed_batch_creates_transactions_predictions_and_alerts(self):
        self._authenticate()
        csv_bytes = _build_csv_bytes([
            _payload_to_row(NORMAL_TRANSACTION_PAYLOAD, 0),
            _payload_to_row(FRAUD_TRANSACTION_PAYLOAD, 1),
        ])
        upload = SimpleUploadedFile("transactions.csv", csv_bytes, content_type="text/csv")

        resp = self.client.post(reverse("transaction-csv-import"), {"file": upload}, format="multipart")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["status"], ImportBatch.Status.COMPLETED)
        self.assertEqual(resp.data["total_rows"], 2)
        self.assertEqual(resp.data["processed_rows"], 2)
        self.assertEqual(resp.data["rejected_rows"], 0)
        self.assertEqual(resp.data["alerts_created"], 1)
        self.assertEqual(resp.data["rejected_details"], [])

        self.assertEqual(ImportBatch.objects.count(), 1)
        self.assertEqual(Transaction.objects.count(), 2)
        self.assertEqual(Prediction.objects.count(), 2)
        self.assertEqual(Alert.objects.count(), 1)

        batch = ImportBatch.objects.first()
        self.assertEqual(Transaction.objects.filter(batch=batch).count(), 2)

    def test_csv_import_partial_batch_handles_invalid_rows(self):
        self._authenticate()
        bad_amount_row = _payload_to_row(NORMAL_TRANSACTION_PAYLOAD, 0)
        bad_amount_row[1] = -25.00
        bad_v1_row = _payload_to_row(NORMAL_TRANSACTION_PAYLOAD, 0)
        bad_v1_row[2] = "not_a_number"

        csv_bytes = _build_csv_bytes([
            _payload_to_row(NORMAL_TRANSACTION_PAYLOAD, 0),
            bad_amount_row,
            _payload_to_row(FRAUD_TRANSACTION_PAYLOAD, 1),
            bad_v1_row,
        ])
        upload = SimpleUploadedFile("partial.csv", csv_bytes, content_type="text/csv")

        resp = self.client.post(reverse("transaction-csv-import"), {"file": upload}, format="multipart")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["status"], ImportBatch.Status.PARTIAL)
        self.assertEqual(resp.data["total_rows"], 4)
        self.assertEqual(resp.data["processed_rows"], 2)
        self.assertEqual(resp.data["rejected_rows"], 2)
        self.assertEqual(resp.data["alerts_created"], 1)
        self.assertEqual(len(resp.data["rejected_details"]), 2)
        self.assertEqual(resp.data["rejected_details"][0]["row"], 3)
        self.assertEqual(resp.data["rejected_details"][1]["row"], 5)

    def test_csv_import_all_invalid_rows_marks_batch_failed(self):
        self._authenticate()
        bad_row = _payload_to_row(NORMAL_TRANSACTION_PAYLOAD, 0)
        bad_row[0] = -5.0
        csv_bytes = _build_csv_bytes([bad_row])
        upload = SimpleUploadedFile("all_bad.csv", csv_bytes, content_type="text/csv")

        resp = self.client.post(reverse("transaction-csv-import"), {"file": upload}, format="multipart")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["status"], ImportBatch.Status.FAILED)
        self.assertEqual(resp.data["processed_rows"], 0)
        self.assertEqual(resp.data["rejected_rows"], 1)
        self.assertEqual(Transaction.objects.count(), 0)

    def test_csv_import_rejects_invalid_files_and_limits(self):
        self._authenticate()

        # Wrong extension
        wrong_ext = SimpleUploadedFile("data.txt", b"Time,Amount\n1,2\n", content_type="text/plain")
        self.assertEqual(
            self.client.post(reverse("transaction-csv-import"), {"file": wrong_ext}, format="multipart").status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Empty file
        empty_file = SimpleUploadedFile("empty.csv", b"", content_type="text/csv")
        self.assertEqual(
            self.client.post(reverse("transaction-csv-import"), {"file": empty_file}, format="multipart").status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Missing required columns
        missing_cols = SimpleUploadedFile("missing.csv", b"Time,Amount,V1\n10,20,0.1\n", content_type="text/csv")
        resp_missing = self.client.post(reverse("transaction-csv-import"), {"file": missing_cols}, format="multipart")
        self.assertEqual(resp_missing.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Missing required columns", resp_missing.data["detail"])

        # > 500 rows
        one_row = _payload_to_row(NORMAL_TRANSACTION_PAYLOAD, 0)
        too_many = _build_csv_bytes([one_row] * 501)
        resp_limit = self.client.post(
            reverse("transaction-csv-import"),
            {"file": SimpleUploadedFile("501.csv", too_many, content_type="text/csv")},
            format="multipart",
        )
        self.assertEqual(resp_limit.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("500", resp_limit.data["detail"])

        # > 5 MB
        oversized = SimpleUploadedFile("big.csv", b"a" * (5 * 1024 * 1024 + 1), content_type="text/csv")
        resp_size = self.client.post(
            reverse("transaction-csv-import"),
            {"file": oversized},
            format="multipart",
        )
        self.assertEqual(resp_size.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("5 MB", resp_size.data["detail"])

        # Non-UTF8 bytes
        bad_encoding = SimpleUploadedFile("bad_enc.csv", b"\xff\xfe\x00\x00", content_type="text/csv")
        resp_enc = self.client.post(
            reverse("transaction-csv-import"),
            {"file": bad_encoding},
            format="multipart",
        )
        self.assertEqual(resp_enc.status_code, status.HTTP_400_BAD_REQUEST)

    def test_import_batch_history_list_and_detail(self):
        self._authenticate()
        csv_bytes = _build_csv_bytes([_payload_to_row(NORMAL_TRANSACTION_PAYLOAD, 0)])
        upload = SimpleUploadedFile("history.csv", csv_bytes, content_type="text/csv")
        created = self.client.post(reverse("transaction-csv-import"), {"file": upload}, format="multipart")
        batch_id = created.data["id"]

        list_resp = self.client.get(reverse("import-batch-list"))
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(list_resp.data["count"], 1)
        self.assertEqual(list_resp.data["results"][0]["file_name"], "history.csv")

        detail_resp = self.client.get(reverse("import-batch-detail", kwargs={"pk": batch_id}))
        self.assertEqual(detail_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_resp.data["id"], batch_id)
        self.assertIn("rejected_details", detail_resp.data)
