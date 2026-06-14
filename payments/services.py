from django.db import transaction
from rest_framework.exceptions import ValidationError
from payments.tasks import process_payment_attempt
from common.choices import OrderStatus, PaymentStatus
from orders.models import Order
from payments.models import PaymentAttempt


def initiate_payment(*, order_id, simulation_type, payment_method):
    try:
        with transaction.atomic():
            order = (
                Order.objects
                .select_for_update()
                .get(id=order_id)
            )

            if order.status == OrderStatus.PAID:
                raise ValidationError({
                    "order": "Paid orders cannot be paid again."
                })

            if order.status == OrderStatus.CANCELLED:
                raise ValidationError({
                    "order": "Cancelled orders cannot be paid."
                })

            if order.status == OrderStatus.EXPIRED:
                raise ValidationError({
                    "order": "Expired orders cannot be paid."
                })

            if order.status == OrderStatus.PAYMENT_PROCESSING:
                raise ValidationError({
                    "order": "Payment is already processing for this order."
                })

            allowed_statuses = [
                OrderStatus.PENDING_PAYMENT,
                OrderStatus.PAYMENT_FAILED,
            ]

            if order.status not in allowed_statuses:
                raise ValidationError({
                    "order": f"Payment cannot be initiated when order status is {order.status}."
                })

            payment_attempt = PaymentAttempt.objects.create(
                order=order,
                amount=order.total_amount,
                status=PaymentStatus.PROCESSING,
                simulation_type=simulation_type,
                payment_method=payment_method,
            )

            order.status = OrderStatus.PAYMENT_PROCESSING
            order.save(update_fields=["status", "updated_at"])

            transaction.on_commit(
                lambda: process_payment_attempt.delay(payment_attempt.id)
            )

            return payment_attempt

    except Order.DoesNotExist:
        raise ValidationError({
            "order_id": "Order not found."
        })