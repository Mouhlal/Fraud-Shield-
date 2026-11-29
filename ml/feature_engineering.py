import numpy as np


RAW_FEATURES = [
    "Time",
    "Amount",
    *[f"V{i}" for i in range(1, 29)]
]


def transform_transaction(transaction):

    missing = set(RAW_FEATURES) - set(transaction)

    if missing:
        raise ValueError(
            f"Missing features: {sorted(missing)}"
        )

    features = {
        name: float(transaction[name])
        for name in RAW_FEATURES
    }

    if not np.isfinite(list(features.values())).all():
        raise ValueError("Invalid numeric values")

    if features["Amount"] < 0:
        raise ValueError("Amount cannot be negative")

    if features["Time"] < 0:
        raise ValueError("Time cannot be negative")

    hour_cycle = (features["Time"] / 3600) % 24

    features["Hour_Sin"] = float(
        np.sin(2 * np.pi * hour_cycle / 24)
    )

    features["Hour_Cos"] = float(
        np.cos(2 * np.pi * hour_cycle / 24)
    )

    features["Log_Amount"] = float(
        np.log1p(features["Amount"])
    )

    return features