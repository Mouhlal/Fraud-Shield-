"""Generate lightweight compatible ML artifacts for CI environments where
gitignored joblib files are not present. Never overwrites existing models.
"""

import argparse
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.preprocessing import MinMaxScaler

from ml.config import ENGINEERED_FEATURES, MODELS_DIR, RANDOM_STATE, RAW_FEATURES
from ml.feature_engineering import engineer_dataframe_features


def generate_ci_models(target_dir: Path = MODELS_DIR, force: bool = False) -> bool:
    rf_path = target_dir / "random_forest.joblib"
    iso_path = target_dir / "isolation_forest.joblib"
    scaler_path = target_dir / "anomaly_scaler.joblib"
    bg_path = target_dir / "shap_background.joblib"

    if not force and all(p.exists() for p in (rf_path, iso_path, scaler_path, bg_path)):
        print("All required ML artifacts already exist; skipping CI generation.")
        return False

    target_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(RANDOM_STATE)

    rows = []
    for idx in range(120):
        is_fraud = 1 if idx < 20 else 0
        row = {
            feat: float(rng.normal(-4.0 if is_fraud else 0.0, 1.0))
            for feat in RAW_FEATURES
        }
        row["Time"] = float(idx * 300)
        row["Amount"] = float(100.0 if is_fraud else 10.0)
        row["Class"] = is_fraud
        rows.append(row)

    df = engineer_dataframe_features(pd.DataFrame(rows))
    X = df[ENGINEERED_FEATURES]
    y = df["Class"]

    rf_model = RandomForestClassifier(
        n_estimators=20,
        max_depth=6,
        class_weight="balanced",
        random_state=RANDOM_STATE,
    )
    rf_model.fit(X, y)

    iso_model = IsolationForest(
        n_estimators=20,
        contamination=0.1,
        random_state=RANDOM_STATE,
    )
    iso_model.fit(X)

    raw_anom = (-iso_model.score_samples(X)).reshape(-1, 1)
    scaler = MinMaxScaler(clip=True)
    scaler.fit(raw_anom)

    background = X.sample(n=50, random_state=RANDOM_STATE)

    joblib.dump(rf_model, rf_path)
    joblib.dump(iso_model, iso_path)
    joblib.dump(scaler, scaler_path)
    joblib.dump(background, bg_path)
    print(f"Generated lightweight CI ML artifacts in {target_dir}")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=MODELS_DIR)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    generate_ci_models(target_dir=args.output_dir, force=args.force)
