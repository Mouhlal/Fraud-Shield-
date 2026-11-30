from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Alert, AlertHistory

User = get_user_model()


class AlertHistorySerializer(serializers.ModelSerializer):
    actor_username = serializers.CharField(
        source="actor.username",
        read_only=True,
        default=None,
    )

    class Meta:
        model = AlertHistory
        fields = [
            "id",
            "action",
            "actor",
            "actor_username",
            "previous_status",
            "new_status",
            "note",
            "created_at",
        ]
        read_only_fields = fields


class AlertListSerializer(serializers.ModelSerializer):
    prediction_id = serializers.UUIDField(source="prediction.id", read_only=True)
    transaction_id = serializers.UUIDField(source="prediction.transaction_id", read_only=True)
    transaction_amount = serializers.DecimalField(
        source="prediction.transaction.amount",
        max_digits=15,
        decimal_places=2,
        read_only=True,
    )
    transaction_time = serializers.FloatField(
        source="prediction.transaction.time",
        read_only=True,
    )
    risk_score = serializers.FloatField(source="prediction.risk_score", read_only=True)
    risk_level = serializers.CharField(source="prediction.risk_level", read_only=True)
    fraud_score = serializers.FloatField(source="prediction.fraud_score", read_only=True)
    anomaly_score = serializers.FloatField(source="prediction.anomaly_score", read_only=True)
    model_version = serializers.CharField(source="prediction.model_version", read_only=True)
    assigned_to_username = serializers.CharField(
        source="assigned_to.username",
        read_only=True,
        default=None,
    )
    reviewed_by_username = serializers.CharField(
        source="reviewed_by.username",
        read_only=True,
        default=None,
    )
    allowed_transitions = serializers.SerializerMethodField()

    class Meta:
        model = Alert
        fields = [
            "id",
            "prediction_id",
            "transaction_id",
            "transaction_amount",
            "transaction_time",
            "risk_score",
            "risk_level",
            "fraud_score",
            "anomaly_score",
            "model_version",
            "status",
            "allowed_transitions",
            "assigned_to",
            "assigned_to_username",
            "reviewed_by",
            "reviewed_by_username",
            "review_notes",
            "reviewed_at",
            "updated_at",
            "created_at",
        ]
        read_only_fields = fields

    def get_allowed_transitions(self, obj) -> list[str]:
        return sorted(Alert.ALLOWED_TRANSITIONS.get(obj.status, set()))


class AlertDetailSerializer(AlertListSerializer):
    decision_threshold = serializers.FloatField(
        source="prediction.decision_threshold",
        read_only=True,
    )
    explanation = serializers.JSONField(source="prediction.explanation", read_only=True)
    transaction_features = serializers.JSONField(
        source="prediction.transaction.features",
        read_only=True,
    )
    actual_class = serializers.IntegerField(
        source="prediction.transaction.actual_class",
        read_only=True,
    )
    history = AlertHistorySerializer(many=True, read_only=True)

    class Meta(AlertListSerializer.Meta):
        fields = AlertListSerializer.Meta.fields + [
            "decision_threshold",
            "explanation",
            "transaction_features",
            "actual_class",
            "history",
        ]
        read_only_fields = fields


class AlertUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=Alert.Status.choices,
        required=False,
    )
    review_notes = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=2000,
    )
    assigned_to = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        required=False,
        allow_null=True,
    )
