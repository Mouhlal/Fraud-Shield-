from functools import lru_cache

from ml.risk_engine import RiskEngine
from ml.feature_engineering import transform_transaction


@lru_cache(maxsize=1)
def get_risk_engine():

    return RiskEngine()


def predict_transaction(transaction):

    features = transform_transaction(transaction)

    engine = get_risk_engine()

    result = engine.predict(features)

    if result["alert"]:

        result = engine.predict_with_explanation(
            features,
            top_n=5
        )

    result["decision_threshold"] = (
        engine.config["decision_threshold"]
    )

    return result