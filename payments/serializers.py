from rest_framework import serializers

from common.choices import PaymentMethod, PaymentSimulationType
from payments.models import PaymentAttempt


class PaymentInitiateSerializer(serializers.Serializer):
    order_id = serializers.IntegerField()
    simulation_type = serializers.ChoiceField(
        choices=PaymentSimulationType.choices
    )
    payment_method = serializers.ChoiceField(
        choices=PaymentMethod.choices,
        default=PaymentMethod.CARD,
        required=False,
    )


class PaymentAttemptSerializer(serializers.ModelSerializer):
    order_id = serializers.IntegerField(source="order.id", read_only=True)
    order_number = serializers.CharField(source="order.order_number", read_only=True)

    class Meta:
        model = PaymentAttempt
        fields = [
            "id",
            "order_id",
            "order_number",
            "amount",
            "status",
            "simulation_type",
            "payment_method",
            "failure_reason",
            "created_at",
            "updated_at",
        ]
