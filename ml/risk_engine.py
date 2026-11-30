import json
import joblib
import numpy as np
import pandas as pd
from ml.explainability import FraudExplainer

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

MODELS_PATH = BASE_DIR / "artifacts" / "models"

METADATA_PATH = BASE_DIR / "artifacts" / "metadata"


class RiskEngine:

    def __init__(self):

        self.rf_model = joblib.load(
            MODELS_PATH / "random_forest.joblib"
        )

        self.iso_model = joblib.load(
            MODELS_PATH / "isolation_forest.joblib"
        )

        self.anomaly_scaler = joblib.load(
            MODELS_PATH / "anomaly_scaler.joblib"
        )

        with open(
            METADATA_PATH / "risk_config.json"
        ) as f:
            self.config = json.load(f)
        self.fraud_explainer = None

    def get_risk_level(self, score):

        if score < self.config["low_threshold"]:
            return "LOW"

        elif score < self.config["decision_threshold"]:
            return "MEDIUM"

        elif score < self.config["critical_threshold"]:
            return "HIGH"

        return "CRITICAL"

    def _prepare_dataframe(self, transaction):

        features = self.config["features"]

        df = pd.DataFrame([transaction])

        missing = set(features) - set(df.columns)

        if missing:
            raise ValueError(
                f"Missing features: {sorted(missing)}"
            )

        df = df[features].apply(
            pd.to_numeric, errors="raise"
        )

        if not np.isfinite(df.to_numpy()).all():
            raise ValueError("Invalid feature values")

        return df

    def _score_dataframe(self, df):

        fraud_score = float(
            self.rf_model.predict_proba(df)[0, 1]
        )

        raw_anomaly = -self.iso_model.score_samples(df)

        anomaly_score = float(
            self.anomaly_scaler.transform(
                raw_anomaly.reshape(-1, 1)
            )[0, 0]
        )

        final_score = (
            self.config["rf_weight"] * fraud_score +
            self.config["iso_weight"] * anomaly_score
        )

        prediction = int(
            final_score >=
            self.config["decision_threshold"]
        )

        result = {
            "fraud_score": round(fraud_score, 4),
            "anomaly_score": round(anomaly_score, 4),
            "risk_score": round(final_score * 100, 2),
            "risk_level": self.get_risk_level(final_score),
            "prediction": prediction,
            "alert": bool(prediction),
            "model_version": self.config["version"]
        }

        return result, anomaly_score

    def _attach_explanation(self, transaction, result, raw_anomaly_score, top_n=5):

        if self.fraud_explainer is None:
            self.fraud_explainer = FraudExplainer(
                model=self.rf_model
            )

        explanation = self.fraud_explainer.explain(
            transaction,
            top_n=top_n
        )

        explanation["anomaly_risk_points"] = (
            raw_anomaly_score *
            self.config["iso_weight"] *
            100
        )

        explanation["reconstructed_risk_score"] = (
            explanation["total_rf_risk_points"] +
            explanation["anomaly_risk_points"]
        )

        result["explanation"] = explanation

        return result

    def predict(self, transaction, explain_if_alert=False, top_n=5):

        df = self._prepare_dataframe(transaction)
        result, raw_anomaly_score = self._score_dataframe(df)

        if explain_if_alert and result["alert"]:
            return self._attach_explanation(
                transaction,
                result,
                raw_anomaly_score,
                top_n=top_n
            )

        return result

    def predict_with_explanation(
        self,
        transaction,
        top_n=5
    ):

        df = self._prepare_dataframe(transaction)
        result, raw_anomaly_score = self._score_dataframe(df)
        return self._attach_explanation(
            transaction,
            result,
            raw_anomaly_score,
            top_n=top_n
        )
