import pandas as pd
import numpy as np
import json

from ml.risk_engine import RiskEngine


def test_explainability():

    engine = RiskEngine()

    df = pd.read_csv(
        "data/processed/val.csv"
    )

    transaction = (
        df[df["Class"] == 1]
        .iloc[0]
        .drop("Class")
        .to_dict()
    )

    result = engine.predict_with_explanation(
        transaction,
        top_n=5
    )

    explanation = result["explanation"]

    assert len(
        explanation["top_features"]
    ) == 5

    assert 0 <= result["risk_score"] <= 100

    assert np.isclose(
        result["risk_score"],
        explanation["reconstructed_risk_score"],
        atol=0.0051
    )

    reconstructed = (
        explanation["base_risk_points"]
        + sum(
            feature["risk_points"]
            for feature in explanation["top_features"]
        )
        + explanation["other_features_risk_points"]
        + explanation["anomaly_risk_points"]
    )

    assert np.isclose(
        reconstructed,
        explanation["reconstructed_risk_score"],
        atol=0.001
    )

    print(json.dumps(result, indent=4))

    print("\nExplainability tests passed!")


if __name__ == "__main__":
    test_explainability()