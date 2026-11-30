import numpy as np
import pandas as pd

from ml.config import ENGINEERED_FEATURES, RAW_FEATURES


def transform_transaction(transaction):
    """Validate and engineer the 33 model features for a single transaction dict."""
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


def engineer_dataframe_features(df):
    """Apply identical feature engineering to a pandas DataFrame (Training/Batch parity)."""
    missing = set(RAW_FEATURES) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    out = df.copy()
    for col in RAW_FEATURES:
        out[col] = pd.to_numeric(out[col], errors="raise").astype(float)

    if (out["Amount"] < 0).any():
        raise ValueError("Amount cannot be negative")
    if (out["Time"] < 0).any():
        raise ValueError("Time cannot be negative")
    if not np.isfinite(out[RAW_FEATURES].to_numpy()).all():
        raise ValueError("Invalid numeric values in DataFrame")

    hour_cycle = (out["Time"] / 3600.0) % 24.0
    out["Hour_Sin"] = np.sin(2.0 * np.pi * hour_cycle / 24.0)
    out["Hour_Cos"] = np.cos(2.0 * np.pi * hour_cycle / 24.0)
    out["Log_Amount"] = np.log1p(out["Amount"])

    ordered_cols = list(ENGINEERED_FEATURES)
    if "Class" in out.columns:
        ordered_cols.append("Class")
    return out[ordered_cols]
