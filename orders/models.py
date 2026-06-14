import uuid
from decimal import Decimal

from django.db import models
from django.utils import timezone

from common.choices import OrderStatus
from common.models import TimeStampedModel
from products.models import Product


def generate_order_number():
    today = timezone.now().strftime("%Y%m%d")
    unique_code = uuid.uuid4().hex[:8].upper()
    return f"ORD-{today}-{unique_code}"


class Order(TimeStampedModel):
    order_number = models.CharField(
        max_length=50,
        unique=True,
        default=generate_order_number,
    )
    customer_name = models.CharField(max_length=255)
    customer_email = models.EmailField()
    status = models.CharField(
        max_length=30,
        choices=OrderStatus.choices,
        default=OrderStatus.PENDING_PAYMENT,
    )
    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    idempotency_key = models.CharField(max_length=255, unique=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.order_number} - {self.status}"


class OrderItem(TimeStampedModel):
    order = models.ForeignKey(
        Order,
        related_name="items",
        on_delete=models.CASCADE,
    )
    product = models.ForeignKey(
        Product,
        related_name="order_items",
        on_delete=models.PROTECT,
    )
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    line_total = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.order.order_number} - {self.product.name} x {self.quantity}"
