from django.db import transaction as db_transaction

from transactions.models import Transaction
from predictions.models import Prediction
from alerts.models import Alert, AlertHistory

from .ml_service import predict_transaction


def process_transaction(data, user, batch=None):

    result = predict_transaction(data)

    with db_transaction.atomic():

        financial_transaction = Transaction.objects.create(
            time=data["Time"],
            amount=data["Amount"],
            features={
                f"V{i}": float(data[f"V{i}"])
                for i in range(1, 29)
            },
            actual_class=data.get("actual_class"),
            created_by=user,
            batch=batch,
        )

        prediction = Prediction.objects.create(
            transaction=financial_transaction,
            fraud_score=result["fraud_score"],
            anomaly_score=result["anomaly_score"],
            risk_score=result["risk_score"],
            risk_level=result["risk_level"],
            prediction=result["prediction"],
            alert=result["alert"],
            model_version=result["model_version"],
            decision_threshold=result["decision_threshold"],
            explanation=result.get("explanation")
        )

        if prediction.alert:

            alert = Alert.objects.create(
                prediction=prediction,
                status=Alert.Status.OPEN
            )
            AlertHistory.objects.create(
                alert=alert,
                actor=user,
                action=AlertHistory.Action.CREATED,
                new_status=Alert.Status.OPEN,
                note="Alert automatically generated from ML risk engine.",
            )

    return prediction