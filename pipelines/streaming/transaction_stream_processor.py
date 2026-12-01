"""Optional Apache Kafka streaming consumer/producer extension for FraudShield.

Processes real-time transaction events from `transactions.raw`, scores them with
the FraudShield RiskEngine, emits scored events to `transactions.scored`, and
forwards flagged events to `fraud.alerts` for analyst review (never auto-blocking).
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from typing import Any

from ml.feature_engineering import transform_transaction
from ml.risk_engine import RiskEngine

logger = logging.getLogger("fraudshield.streaming")

INPUT_TOPIC = os.getenv("KAFKA_INPUT_TOPIC", "transactions.raw")
SCORED_TOPIC = os.getenv("KAFKA_SCORED_TOPIC", "transactions.scored")
ALERTS_TOPIC = os.getenv("KAFKA_ALERTS_TOPIC", "fraud.alerts")


def process_stream_event(
    event: dict[str, Any],
    engine: RiskEngine | None = None,
) -> dict[str, Any]:
    """Validate, engineer features, and score a single JSON transaction event."""
    risk_engine = engine or RiskEngine()
    raw_features = event.get("features", event)
    engineered = transform_transaction(raw_features)
    prediction = risk_engine.predict(engineered, explain_if_alert=True, top_n=5)

    scored_event: dict[str, Any] = {
        "transaction_id": event.get("transaction_id"),
        "scored_at": datetime.now(timezone.utc).isoformat(),
        "fraud_score": prediction["fraud_score"],
        "anomaly_score": prediction["anomaly_score"],
        "risk_score": prediction["risk_score"],
        "risk_level": prediction["risk_level"],
        "alert": prediction["alert"],
        "model_version": prediction["model_version"],
        "decision_policy": "HUMAN_IN_THE_LOOP_ONLY",
    }

    if prediction["alert"] and "explanation" in prediction:
        scored_event["top_shap_factors"] = prediction["explanation"].get("top_features", [])

    return scored_event


def run_kafka_worker(bootstrap_servers: str | None = None) -> None:
    """Run blocking Kafka consumer loop when `kafka-python` is installed."""
    try:
        from kafka import KafkaConsumer, KafkaProducer
    except ImportError as exc:
        raise RuntimeError(
            "Optional dependency `kafka-python` is not installed. "
            "Install it in an isolated streaming environment to run the Kafka worker."
        ) from exc

    servers = bootstrap_servers or os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    engine = RiskEngine()

    consumer = KafkaConsumer(
        INPUT_TOPIC,
        bootstrap_servers=servers,
        value_deserializer=lambda raw: json.loads(raw.decode("utf-8")),
        auto_offset_reset="latest",
        enable_auto_commit=True,
        group_id="fraudshield-risk-scorer",
    )
    producer = KafkaProducer(
        bootstrap_servers=servers,
        value_serializer=lambda payload: json.dumps(payload).encode("utf-8"),
    )

    logger.info("Listening on Kafka topic '%s' (%s)...", INPUT_TOPIC, servers)
    try:
        for message in consumer:
            scored = process_stream_event(message.value, engine=engine)
            producer.send(SCORED_TOPIC, scored)
            if scored["alert"]:
                producer.send(ALERTS_TOPIC, scored)
            producer.flush()
    finally:
        consumer.close()
        producer.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run_kafka_worker()
