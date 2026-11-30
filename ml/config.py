from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"
MODELS_DIR = ARTIFACTS_DIR / "models"
METRICS_DIR = ARTIFACTS_DIR / "metrics"
METADATA_DIR = ARTIFACTS_DIR / "metadata"

RAW_FEATURES = [
    "Time",
    "Amount",
    *[f"V{i}" for i in range(1, 29)],
]

ENGINEERED_FEATURES = [
    *RAW_FEATURES,
    "Hour_Sin",
    "Hour_Cos",
    "Log_Amount",
]

RANDOM_STATE = 42
TRAIN_RATIO = 0.70
VAL_RATIO = 0.15
TEST_RATIO = 0.15

RF_WEIGHT = 0.9
ISO_WEIGHT = 0.1

DEFAULT_RF_PARAMS = {
    "n_estimators": 100,
    "max_depth": 12,
    "min_samples_leaf": 2,
    "class_weight": "balanced",
    "random_state": RANDOM_STATE,
    "n_jobs": -1,
}

DEFAULT_ISO_PARAMS = {
    "n_estimators": 100,
    "contamination": 0.002,
    "random_state": RANDOM_STATE,
    "n_jobs": -1,
}

KNOWN_LIMITATIONS = [
    "Dataset features V1..V28 are anonymized PCA components without domain semantics.",
    "Severe class imbalance (~0.172% fraud rate in original dataset).",
    "Initial train/validation/test splits use stratified random partitioning rather than temporal out-of-time evaluation.",
    "Hybrid Risk Score (0-100) is an operational decision-support index, not a calibrated probability.",
    "Real-world deployment requires temporal validation and periodic drift monitoring.",
    "Secondary risk bands (LOW/MEDIUM/CRITICAL) are heuristic thresholds around the validation F1 threshold.",
]
