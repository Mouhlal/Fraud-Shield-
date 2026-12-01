"""Optional Apache Airflow batch DAG extension for FraudShield.

Schedules periodic model-manifest checksum verification and batch scoring over
landed transaction CSV files without impacting the core synchronous API.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

from ml.config import METADATA_DIR, MODELS_DIR
from ml.feature_engineering import engineer_dataframe_features
from ml.manifest import sha256_file
from ml.risk_engine import RiskEngine


def verify_manifest_integrity(
    manifest_path: Path | None = None,
    models_dir: Path = MODELS_DIR,
) -> dict[str, bool]:
    """Verify SHA-256 checksums recorded in `model_manifest.json`."""
    target = manifest_path or (METADATA_DIR / "model_manifest.json")
    if not target.exists():
        return {}

    with open(target, encoding="utf-8") as f:
        manifest = json.load(f)

    report: dict[str, bool] = {}
    for filename, meta in manifest.get("artifacts", {}).items():
        artifact_path = models_dir / filename
        report[filename] = (
            artifact_path.exists() and sha256_file(artifact_path) == meta.get("sha256")
        )
    return report


def run_batch_scoring_task(
    input_csv: str | Path,
    output_csv: str | Path | None = None,
    manifest_path: Path | None = None,
    engine: RiskEngine | None = None,
) -> dict[str, Any]:
    """Verify ML manifest integrity and score a landed batch CSV file."""
    checksum_report = verify_manifest_integrity(manifest_path=manifest_path)
    mismatches = [name for name, valid in checksum_report.items() if not valid]
    if mismatches:
        raise RuntimeError(f"Model manifest checksum mismatch for: {mismatches}")

    raw_df = pd.read_csv(input_csv)
    engineered_df = engineer_dataframe_features(raw_df)

    risk_engine = engine or RiskEngine()
    results = []
    alerts_count = 0

    for idx, row in engineered_df.iterrows():
        prediction = risk_engine.predict(row.to_dict())
        if prediction["alert"]:
            alerts_count += 1
        results.append(
            {
                "row_index": int(idx),
                "fraud_score": prediction["fraud_score"],
                "anomaly_score": prediction["anomaly_score"],
                "risk_score": prediction["risk_score"],
                "risk_level": prediction["risk_level"],
                "alert": prediction["alert"],
                "model_version": prediction["model_version"],
            }
        )

    scored_df = pd.DataFrame(results)
    if output_csv is not None:
        out_path = Path(output_csv)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        scored_df.to_csv(out_path, index=False)

    return {
        "processed_rows": len(scored_df),
        "alerts_flagged": alerts_count,
        "output_csv": str(output_csv) if output_csv else None,
    }


try:
    from airflow import DAG
    from airflow.operators.python import PythonOperator

    DEFAULT_ARGS = {
        "owner": "fraudshield",
        "depends_on_past": False,
        "email_on_failure": False,
        "retries": 1,
        "retry_delay": timedelta(minutes=5),
    }

    with DAG(
        dag_id="fraudshield_batch_scoring",
        default_args=DEFAULT_ARGS,
        description="Daily batch scoring & model manifest check for FraudShield",
        schedule="@daily",
        start_date=datetime(2026, 1, 1),
        catchup=False,
        tags=["fraudshield", "ml", "batch"],
    ) as dag:
        batch_score = PythonOperator(
            task_id="score_daily_transactions",
            python_callable=run_batch_scoring_task,
            op_kwargs={
                "input_csv": "/opt/fraudshield/data/incoming/transactions.csv",
                "output_csv": "/opt/fraudshield/data/scored/transactions_scored.csv",
            },
        )
except ImportError:
    dag = None
