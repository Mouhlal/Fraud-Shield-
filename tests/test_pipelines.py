import tempfile
import unittest
from pathlib import Path

import pandas as pd

from ml.risk_engine import RiskEngine
from pipelines.airflow.fraudshield_batch_dag import (
    run_batch_scoring_task,
    verify_manifest_integrity,
)
from pipelines.streaming.transaction_stream_processor import process_stream_event
from tests.test_ml_pipeline import FRAUD_RAW


class PipelineExtensionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = RiskEngine()

    def test_airflow_batch_scoring_task_scores_csv_and_writes_output(self):
        normal_row = {key: 0.0 for key in FRAUD_RAW}
        normal_row["Time"] = 1200.0
        normal_row["Amount"] = 15.0

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            input_csv = tmp_path / "incoming.csv"
            output_csv = tmp_path / "scored.csv"

            pd.DataFrame([FRAUD_RAW, normal_row]).to_csv(input_csv, index=False)
            report = run_batch_scoring_task(
                input_csv=input_csv,
                output_csv=output_csv,
                engine=self.engine,
            )

            self.assertEqual(report["processed_rows"], 2)
            self.assertEqual(report["alerts_flagged"], 1)
            self.assertTrue(output_csv.exists())

            scored = pd.read_csv(output_csv)
            self.assertEqual(len(scored), 2)
            self.assertTrue(bool(scored.iloc[0]["alert"]))
            self.assertFalse(bool(scored.iloc[1]["alert"]))

    def test_manifest_integrity_passes_for_current_artifacts(self):
        report = verify_manifest_integrity()
        self.assertTrue(report)
        self.assertTrue(all(report.values()))

    def test_kafka_stream_event_scores_and_explains_fraud_without_blocking(self):
        event = {
            "transaction_id": "tx-stream-001",
            "features": FRAUD_RAW,
        }
        scored = process_stream_event(event, engine=self.engine)

        self.assertEqual(scored["transaction_id"], "tx-stream-001")
        self.assertTrue(scored["alert"])
        self.assertEqual(scored["decision_policy"], "HUMAN_IN_THE_LOOP_ONLY")
        self.assertIn("top_shap_factors", scored)
        self.assertGreater(len(scored["top_shap_factors"]), 0)
