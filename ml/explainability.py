import json
import joblib
import shap
import numpy as np
import pandas as pd

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

MODELS_PATH = BASE_DIR / "artifacts" / "models"

METADATA_PATH = BASE_DIR / "artifacts" / "metadata"


class FraudExplainer:

    def __init__(self, model=None):

        self.model = (
            model if model is not None
            else joblib.load(
                MODELS_PATH / "random_forest.joblib"
            )
        )

        self.background = joblib.load(
            MODELS_PATH / "shap_background.joblib"
        )

        with open(
            METADATA_PATH / "risk_config.json"
        ) as f:
            self.config = json.load(f)

        self.features = self.config["features"]

        self.explainer = shap.TreeExplainer(
            self.model,
            data=self.background[self.features],
            feature_perturbation="interventional",
            model_output="probability"
        )

    def explain(self, transaction, top_n=5):

        df = pd.DataFrame([transaction])

        missing = set(self.features) - set(df.columns)

        if missing:
            raise ValueError(
                f"Missing features: {sorted(missing)}"
            )

        df = df[self.features].apply(
            pd.to_numeric,
            errors="raise"
        )

        if not np.isfinite(df.to_numpy()).all():
            raise ValueError("Invalid feature values")

        explanation = self.explainer(df)

        fraud_explanation = explanation[:, :, 1]

        values = fraud_explanation.values[0]

        base_value = float(
            fraud_explanation.base_values[0]
        )

        fraud_score = float(
            self.model.predict_proba(df)[0, 1]
        )

        rf_weight = self.config["rf_weight"]

        contributions = []

        for feature, value, shap_value in zip(
            self.features,
            df.iloc[0].values,
            values
        ):

            contributions.append({
                "feature": feature,
                "value": float(value),
                "shap_value": float(shap_value),
                "risk_points": float(
                    shap_value * rf_weight * 100
                ),
                "direction": (
                    "INCREASE"
                    if shap_value > 0
                    else "DECREASE"
                    if shap_value < 0
                    else "NEUTRAL"
                )
            })

        contributions.sort(
            key=lambda item: abs(item["shap_value"]),
            reverse=True
        )

        reconstructed = base_value + values.sum()

        if not np.isclose(
            reconstructed,
            fraud_score,
            atol=1e-5
        ):
            raise ValueError(
                "SHAP reconstruction failed"
            )

        top_features = contributions[:top_n]

        remaining = contributions[top_n:]

        return {
            "method": "SHAP",
            "explained_model": "Random Forest",
            "explained_class": 1,
            "base_value": base_value,
            "base_risk_points": (
                base_value * rf_weight * 100
            ),
            "fraud_score": fraud_score,
            "top_features": top_features,
            "other_features_risk_points": sum(
                item["risk_points"]
                for item in remaining
            ),
            "total_rf_risk_points": (
                fraud_score * rf_weight * 100
            )
        }