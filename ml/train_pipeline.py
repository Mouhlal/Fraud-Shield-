"""Reproducible ML training and comparative evaluation pipeline for FraudShield.

Writes candidate artifacts to a staging directory by default so production models
are never overwritten without explicit comparative validation and promotion.
"""

import argparse
import json
import logging
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler

from ml.config import (
    DATA_DIR,
    DEFAULT_ISO_PARAMS,
    DEFAULT_RF_PARAMS,
    ENGINEERED_FEATURES,
    ISO_WEIGHT,
    METRICS_DIR,
    RANDOM_STATE,
    RF_WEIGHT,
    TEST_RATIO,
    VAL_RATIO,
)
from ml.feature_engineering import engineer_dataframe_features

logger = logging.getLogger(__name__)


def load_and_split_dataset(raw_csv_path: Path):
    """Load raw dataset, remove exact duplicates, engineer features, and split."""
    raw_df = pd.read_csv(raw_csv_path)
    clean_df = raw_df.drop_duplicates().reset_index(drop=True)
    engineered_df = engineer_dataframe_features(clean_df)

    X = engineered_df[ENGINEERED_FEATURES]
    y = engineered_df["Class"].astype(int)

    X_train, X_temp, y_train, y_temp = train_test_split(
        X,
        y,
        test_size=(VAL_RATIO + TEST_RATIO),
        stratify=y,
        random_state=RANDOM_STATE,
    )
    relative_test = TEST_RATIO / (VAL_RATIO + TEST_RATIO)
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp,
        y_temp,
        test_size=relative_test,
        stratify=y_temp,
        random_state=RANDOM_STATE,
    )
    return X_train, X_val, X_test, y_train, y_val, y_test


def evaluate_hybrid_scores(y_true, scores, threshold: float) -> dict:
    preds = (scores >= threshold).astype(int)
    return {
        "precision": float(precision_score(y_true, preds, zero_division=0)),
        "recall": float(recall_score(y_true, preds, zero_division=0)),
        "f1": float(f1_score(y_true, preds, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, scores)),
        "average_precision": float(average_precision_score(y_true, scores)),
    }


def run_training_pipeline(
    raw_csv_path: Path,
    output_dir: Path,
    baseline_metrics_path: Path | None = None,
) -> dict:
    """Train candidate models in output_dir and compare against baseline test metrics."""
    X_train, X_val, X_test, y_train, y_val, y_test = load_and_split_dataset(raw_csv_path)

    rf_model = RandomForestClassifier(**DEFAULT_RF_PARAMS)
    rf_model.fit(X_train, y_train)

    iso_model = IsolationForest(**DEFAULT_ISO_PARAMS)
    iso_model.fit(X_train)

    train_raw_anomaly = (-iso_model.score_samples(X_train)).reshape(-1, 1)
    anomaly_scaler = MinMaxScaler(clip=True)
    anomaly_scaler.fit(train_raw_anomaly)

    def hybrid_score(X_split):
        rf_prob = rf_model.predict_proba(X_split)[:, 1]
        raw_anom = (-iso_model.score_samples(X_split)).reshape(-1, 1)
        anom_norm = anomaly_scaler.transform(raw_anom).ravel()
        return RF_WEIGHT * rf_prob + ISO_WEIGHT * anom_norm

    val_scores = hybrid_score(X_val)
    best_threshold = 0.5
    best_f1 = -1.0
    for candidate in np.linspace(0.20, 0.85, 66):
        score = f1_score(y_val, (val_scores >= candidate).astype(int), zero_division=0)
        if score > best_f1:
            best_f1 = score
            best_threshold = float(candidate)

    test_scores = hybrid_score(X_test)
    candidate_metrics = evaluate_hybrid_scores(y_test, test_scores, best_threshold)

    output_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(rf_model, output_dir / "random_forest.joblib")
    joblib.dump(iso_model, output_dir / "isolation_forest.joblib")
    joblib.dump(anomaly_scaler, output_dir / "anomaly_scaler.joblib")

    background = X_train.sample(n=min(100, len(X_train)), random_state=RANDOM_STATE)
    joblib.dump(background, output_dir / "shap_background.joblib")

    comparison = {"candidate_metrics": candidate_metrics, "threshold": best_threshold, "promote": True}
    if baseline_metrics_path and baseline_metrics_path.exists():
        with open(baseline_metrics_path, encoding="utf-8") as f:
            baseline = json.load(f)
        comparison["baseline_metrics"] = baseline
        comparison["promote"] = candidate_metrics["f1"] >= baseline.get("f1", 0.0)

    with open(output_dir / "candidate_report.json", "w", encoding="utf-8") as f:
        json.dump(comparison, f, indent=4)

    logger.info("Candidate training complete. Metrics: %s", candidate_metrics)
    return comparison


def main():
    parser = argparse.ArgumentParser(description="FraudShield reproducible ML retraining script")
    parser.add_argument(
        "--raw-csv",
        type=Path,
        default=DATA_DIR / "raw" / "creditcard.csv",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DATA_DIR / "candidate_models",
    )
    parser.add_argument(
        "--baseline-metrics",
        type=Path,
        default=METRICS_DIR / "final_test_metrics.json",
    )
    args = parser.parse_args()
    report = run_training_pipeline(args.raw_csv, args.output_dir, args.baseline_metrics)
    print(json.dumps(report, indent=4))


if __name__ == "__main__":
    main()
