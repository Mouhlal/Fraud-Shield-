from functools import lru_cache

from ml.feature_engineering import transform_transaction
from ml.risk_engine import RiskEngine


@lru_cache(maxsize=1)
def get_risk_engine():
    return RiskEngine()


def predict_transaction(transaction):

    features = transform_transaction(transaction)

    engine = get_risk_engine()

    result = engine.predict(
        features,
        explain_if_alert=True,
        top_n=5,
    )

    result["decision_threshold"] = (
        engine.config["decision_threshold"]
    )

    return result
