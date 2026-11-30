"""Generate and verify a reproducibility manifest for FraudShield ML artifacts."""

import hashlib
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import shap
import sklearn

from ml.config import (
    ENGINEERED_FEATURES,
    KNOWN_LIMITATIONS,
    METADATA_DIR,
    MODELS_DIR,
)

MODEL_FILES = [
    "random_forest.joblib",
    "isolation_forest.joblib",
    "anomaly_scaler.joblib",
    "shap_background.joblib",
    "logistic_regression.joblib",
    "xgboost.joblib",
    "preprocessing_pipeline.joblib",
    "best_supervised_model.joblib",
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_manifest(models_dir: Path = MODELS_DIR, metadata_dir: Path = METADATA_DIR) -> dict:
    risk_config_path = metadata_dir / "risk_config.json"
    with open(risk_config_path, encoding="utf-8") as f:
        risk_config = json.load(f)

    artifacts = {}
    for filename in MODEL_FILES:
        file_path = models_dir / filename
        if file_path.exists():
            artifacts[filename] = {
                "size_bytes": file_path.stat().st_size,
                "sha256": sha256_file(file_path),
            }

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model_version": risk_config["version"],
        "primary_supervised_model": risk_config["model"],
        "feature_count": len(ENGINEERED_FEATURES),
        "features": ENGINEERED_FEATURES,
        "risk_weights": {
            "random_forest": risk_config["rf_weight"],
            "isolation_forest": risk_config["iso_weight"],
        },
        "thresholds": {
            "low": risk_config["low_threshold"],
            "decision": risk_config["decision_threshold"],
            "critical": risk_config["critical_threshold"],
        },
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scikit_learn": sklearn.__version__,
            "shap": shap.__version__,
            "joblib": joblib.__version__,
        },
        "artifacts": artifacts,
        "limitations": KNOWN_LIMITATIONS,
    }


def save_manifest(output_path: Path | None = None) -> Path:
    target = output_path or (METADATA_DIR / "model_manifest.json")
    manifest = build_manifest()
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=4)
    return target


if __name__ == "__main__":
    out = save_manifest()
    print(f"Saved model manifest to {out}")
