import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from ml.config import ENGINEERED_FEATURES, KNOWN_LIMITATIONS, METADATA_DIR, MODELS_DIR, RAW_FEATURES
from ml.feature_engineering import engineer_dataframe_features, transform_transaction
from ml.manifest import build_manifest, sha256_file
from ml.train_pipeline import run_training_pipeline

FRAUD_RAW = {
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
}


class MLPipelineIndustrializationTests(unittest.TestCase):
    def test_training_and_inference_feature_engineering_parity(self):
        single = transform_transaction(FRAUD_RAW)
        batch_df = engineer_dataframe_features(pd.DataFrame([FRAUD_RAW]))

        self.assertEqual(list(batch_df.columns), ENGINEERED_FEATURES)
        self.assertEqual(len(single), 33)

        for feature in ENGINEERED_FEATURES:
            self.assertAlmostEqual(single[feature], float(batch_df.iloc[0][feature]), places=12)

    def test_manifest_documents_limitations_and_checksums(self):
        manifest_path = METADATA_DIR / "model_manifest.json"
        self.assertTrue(manifest_path.exists())

        with open(manifest_path, encoding="utf-8") as f:
            manifest = json.load(f)

        self.assertEqual(manifest["feature_count"], 33)
        self.assertEqual(manifest["limitations"], KNOWN_LIMITATIONS)

        rf_file = MODELS_DIR / "random_forest.joblib"
        if rf_file.exists():
            self.assertIn("random_forest.joblib", manifest["artifacts"])
            self.assertEqual(
                manifest["artifacts"]["random_forest.joblib"]["sha256"],
                sha256_file(rf_file),
            )

    def test_reproducible_training_pipeline_runs_in_isolation(self):
        rng = np.random.default_rng(42)
        rows = []
        for idx in range(60):
            is_fraud = 1 if idx < 10 else 0
            row = {feat: float(rng.normal(2.5 if is_fraud else 0.0, 1.0)) for feat in RAW_FEATURES}
            row["Time"] = float(idx * 100)
            row["Amount"] = float(abs(row["Amount"]) * 50 + 1)
            row["Class"] = is_fraud
            rows.append(row)

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            raw_csv = tmp_path / "synthetic.csv"
            out_dir = tmp_path / "candidate"
            pd.DataFrame(rows).to_csv(raw_csv, index=False)

            report = run_training_pipeline(raw_csv, out_dir)
            self.assertIn("candidate_metrics", report)
            self.assertTrue((out_dir / "random_forest.joblib").exists())
            self.assertTrue((out_dir / "isolation_forest.joblib").exists())
            self.assertTrue((out_dir / "anomaly_scaler.joblib").exists())
            self.assertTrue((out_dir / "candidate_report.json").exists())

    def test_risk_engine_non_regression_on_reference_sample(self):
        rf_file = MODELS_DIR / "random_forest.joblib"
        if not rf_file.exists():
            self.skipTest("Local joblib artifacts not present in CI environment.")

        from ml.risk_engine import RiskEngine

        engine = RiskEngine()
        features = transform_transaction(FRAUD_RAW)
        result = engine.predict_with_explanation(features, top_n=5)
        self.assertAlmostEqual(result["risk_score"], 95.99, delta=0.05)
        self.assertEqual(result["risk_level"], "CRITICAL")
        self.assertTrue(result["alert"])
        self.assertAlmostEqual(
            result["risk_score"],
            result["explanation"]["reconstructed_risk_score"],
            delta=0.01,
        )

    def test_build_manifest_schema(self):
        manifest = build_manifest()
        self.assertEqual(manifest["model_version"], "1.0.0")
        self.assertEqual(manifest["risk_weights"]["random_forest"], 0.9)


if __name__ == "__main__":
    unittest.main()
