import csv
import json
from collections import defaultdict
from datetime import timedelta
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.db.models import Avg, Count, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from alerts.models import Alert
from alerts.serializers import AlertListSerializer
from predictions.models import Prediction
from transactions.models import ImportBatch, Transaction
from transactions.serializers import ImportBatchSerializer, TransactionListSerializer

ARTIFACTS_DIR = Path(settings.PROJECT_ROOT) / "artifacts"


def _read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        rows = []
        for row in reader:
            parsed = {}
            for key, value in row.items():
                try:
                    num = float(value)
                    parsed[key] = int(num) if num.is_integer() and "." not in value else num
                except (ValueError, TypeError):
                    parsed[key] = value
            rows.append(parsed)
        return rows


@lru_cache(maxsize=1)
def get_static_model_metrics():
    """Load ML evaluation artifacts calculated on the offline dataset splits."""
    metrics_dir = ARTIFACTS_DIR / "metrics"
    metadata_dir = ARTIFACTS_DIR / "metadata"

    return {
        "evaluation_scope": "offline_test_set",
        "risk_config": _read_json(metadata_dir / "risk_config.json"),
        "preprocessing_metadata": _read_json(metadata_dir / "preprocessing_metadata.json"),
        "final_test_metrics": _read_json(metrics_dir / "final_test_metrics.json"),
        "anomaly_detection_metrics": _read_json(metrics_dir / "anomaly_detection_metrics.json"),
        "supervised_comparison": _read_csv(metrics_dir / "supervised_models_comparison.csv"),
        "hybrid_comparison": _read_csv(metrics_dir / "hybrid_comparison.csv"),
        "threshold_comparison": _read_csv(metrics_dir / "threshold_comparison.csv"),
        "shap_feature_importance": _read_csv(metrics_dir / "shap_feature_importance.csv"),
        "disclaimers": {
            "score_calibration": "Risk Score (0-100) is a weighted hybrid index, not a calibrated fraud probability.",
            "pca_features": "Features V1 to V28 are anonymized PCA components with no invented business labels.",
            "decision_support": "FraudShield is a decision-support tool; model alerts require analyst review before confirmation.",
        },
    }


def _compute_operational_shap_summary(limit=10):
    """Aggregate top SHAP risk point contributions across stored suspicious predictions."""
    explanations = (
        Prediction.objects.filter(explanation__isnull=False)
        .order_by("-created_at")
        .values_list("explanation", flat=True)[:500]
    )

    stats = defaultdict(lambda: {"occurrences": 0, "sum_abs_risk_points": 0.0, "sum_signed_risk_points": 0.0})
    for explanation in explanations:
        if not isinstance(explanation, dict):
            continue
        for item in explanation.get("top_features", []):
            feature = item.get("feature")
            risk_points = item.get("risk_points")
            if feature is None or risk_points is None:
                continue
            entry = stats[feature]
            entry["occurrences"] += 1
            entry["sum_abs_risk_points"] += abs(float(risk_points))
            entry["sum_signed_risk_points"] += float(risk_points)

    summary = []
    for feature, entry in stats.items():
        count = entry["occurrences"]
        summary.append({
            "feature": feature,
            "occurrences": count,
            "mean_abs_risk_points": round(entry["sum_abs_risk_points"] / count, 4),
            "mean_signed_risk_points": round(entry["sum_signed_risk_points"] / count, 4),
        })

    summary.sort(key=lambda item: item["mean_abs_risk_points"], reverse=True)
    return summary[:limit]


def build_dashboard_overview(days=30):
    """Aggregate live operational KPIs, distributions, trends, and recent activity."""
    tx_agg = Transaction.objects.aggregate(
        total_transactions=Count("id"),
        total_amount=Sum("amount"),
    )
    total_transactions = tx_agg["total_transactions"] or 0
    total_amount = float(tx_agg["total_amount"] or 0)

    pred_agg = Prediction.objects.aggregate(
        total_predictions=Count("id"),
        suspicious_transactions=Count("id", filter=Q(prediction=1)),
        average_risk_score=Avg("risk_score"),
    )
    suspicious_transactions = pred_agg["suspicious_transactions"] or 0
    total_predictions = pred_agg["total_predictions"] or 0
    suspicious_rate = (
        round((suspicious_transactions / total_predictions) * 100, 2)
        if total_predictions > 0
        else 0.0
    )

    alert_agg = Alert.objects.aggregate(
        total_alerts=Count("id"),
        open_alerts=Count("id", filter=Q(status=Alert.Status.OPEN)),
        under_review_alerts=Count("id", filter=Q(status=Alert.Status.UNDER_REVIEW)),
        confirmed_frauds=Count("id", filter=Q(status=Alert.Status.CONFIRMED)),
        dismissed_alerts=Count("id", filter=Q(status=Alert.Status.DISMISSED)),
        critical_open_alerts=Count(
            "id",
            filter=Q(
                prediction__risk_level=Prediction.RiskLevel.CRITICAL,
                status__in=[Alert.Status.OPEN, Alert.Status.UNDER_REVIEW],
            ),
        ),
        critical_total_alerts=Count(
            "id",
            filter=Q(prediction__risk_level=Prediction.RiskLevel.CRITICAL),
        ),
    )

    risk_counts_raw = (
        Prediction.objects.values("risk_level")
        .annotate(count=Count("id"))
    )
    risk_map = {row["risk_level"]: row["count"] for row in risk_counts_raw}
    risk_distribution = {
        level: risk_map.get(level, 0)
        for level in Prediction.RiskLevel.values
    }

    alert_counts_raw = (
        Alert.objects.values("status")
        .annotate(count=Count("id"))
    )
    alert_map = {row["status"]: row["count"] for row in alert_counts_raw}
    alert_status_distribution = {
        status_choice: alert_map.get(status_choice, 0)
        for status_choice in Alert.Status.values
    }

    cutoff = timezone.now() - timedelta(days=days)

    tx_trends_qs = (
        Transaction.objects.filter(created_at__gte=cutoff)
        .annotate(date=TruncDate("created_at"))
        .values("date")
        .annotate(
            total_count=Count("id", distinct=True),
            suspicious_count=Count("id", filter=Q(predictions__prediction=1), distinct=True),
            total_amount=Sum("amount"),
        )
        .order_by("date")
    )
    transaction_trends = [
        {
            "date": row["date"].isoformat(),
            "total_count": row["total_count"],
            "suspicious_count": row["suspicious_count"],
            "total_amount": float(row["total_amount"] or 0),
        }
        for row in tx_trends_qs
    ]

    alert_trends_qs = (
        Alert.objects.filter(created_at__gte=cutoff)
        .annotate(date=TruncDate("created_at"))
        .values("date")
        .annotate(
            total_count=Count("id"),
            critical_count=Count(
                "id",
                filter=Q(prediction__risk_level=Prediction.RiskLevel.CRITICAL),
            ),
            confirmed_count=Count("id", filter=Q(status=Alert.Status.CONFIRMED)),
        )
        .order_by("date")
    )
    alert_trends = [
        {
            "date": row["date"].isoformat(),
            "total_count": row["total_count"],
            "critical_count": row["critical_count"],
            "confirmed_count": row["confirmed_count"],
        }
        for row in alert_trends_qs
    ]

    recent_transactions = TransactionListSerializer(
        Transaction.objects.select_related("created_by", "batch")
        .prefetch_related("predictions__alert_details")[:5],
        many=True,
    ).data

    recent_alerts = AlertListSerializer(
        Alert.objects.select_related(
            "prediction",
            "prediction__transaction",
            "assigned_to",
            "reviewed_by",
        )[:5],
        many=True,
    ).data

    recent_imports = ImportBatchSerializer(
        ImportBatch.objects.select_related("uploaded_by")[:5],
        many=True,
    ).data

    static_metrics = get_static_model_metrics()

    return {
        "kpis": {
            "total_transactions": total_transactions,
            "total_recorded_amount": round(total_amount, 2),
            "suspicious_transactions": suspicious_transactions,
            "confirmed_frauds": alert_agg["confirmed_frauds"] or 0,
            "dismissed_alerts": alert_agg["dismissed_alerts"] or 0,
            "suspicious_rate": suspicious_rate,
            "open_alerts": alert_agg["open_alerts"] or 0,
            "under_review_alerts": alert_agg["under_review_alerts"] or 0,
            "critical_alerts": alert_agg["critical_open_alerts"] or 0,
            "critical_total_alerts": alert_agg["critical_total_alerts"] or 0,
            "average_risk_score": round(float(pred_agg["average_risk_score"] or 0), 2),
        },
        "risk_distribution": risk_distribution,
        "alert_status_distribution": alert_status_distribution,
        "transaction_trends": transaction_trends,
        "alert_trends": alert_trends,
        "recent_transactions": recent_transactions,
        "recent_alerts": recent_alerts,
        "recent_imports": recent_imports,
        "top_shap_features": {
            "global_test_importance": static_metrics["shap_feature_importance"][:10],
            "operational_top_contributors": _compute_operational_shap_summary(limit=10),
        },
        "model_evaluation_metrics": {
            "evaluation_scope": static_metrics["evaluation_scope"],
            "model": static_metrics["risk_config"]["model"],
            "version": static_metrics["risk_config"]["version"],
            "decision_threshold": static_metrics["risk_config"]["decision_threshold"],
            "metrics": static_metrics["final_test_metrics"],
        },
    }
