from django.db import models

from common.choices import PaymentMethod, PaymentSimulationType, PaymentStatus
from common.models import TimeStampedModel
from orders.models import Order


class PaymentAttempt(TimeStampedModel):
    order = models.ForeignKey(
        Order,
        related_name="payment_attempts",
        on_delete=models.CASCADE,
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=30,
        choices=PaymentStatus.choices,
        default=PaymentStatus.INITIATED,
    )
    simulation_type = models.CharField(
        max_length=30,
        choices=PaymentSimulationType.choices,
    )
    payment_method = models.CharField(
        max_length=30,
        choices=PaymentMethod.choices,
        default=PaymentMethod.CARD,
    )
    failure_reason = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.order.order_number} - {self.status}"
