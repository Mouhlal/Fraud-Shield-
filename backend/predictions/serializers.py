import math

from rest_framework import serializers

from .models import Prediction


class PredictionInputSerializer(serializers.Serializer):

    Time = serializers.FloatField(min_value=0)

    Amount = serializers.DecimalField(
        max_digits=15,
        decimal_places=2,
        min_value=0
    )

    actual_class = serializers.ChoiceField(
        choices=[0, 1],
        required=False,
        allow_null=True
    )

    def get_fields(self):

        fields = super().get_fields()

        for i in range(1, 29):
            fields[f"V{i}"] = serializers.FloatField()

        return fields

    def validate(self, attrs):

        for key, value in attrs.items():

            if key == "actual_class":
                continue

            if not math.isfinite(float(value)):
                raise serializers.ValidationError({
                    key: "Value must be finite."
                })

        return attrs


class PredictionSerializer(serializers.ModelSerializer):

    class Meta:

        model = Prediction

        fields = "__all__"

        read_only_fields = [
            field.name
            for field in Prediction._meta.fields
        ]