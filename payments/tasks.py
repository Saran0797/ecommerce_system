import time

from celery import shared_task
from django.db import transaction

from common.choices import OrderStatus, PaymentSimulationType, PaymentStatus
from payments.models import PaymentAttempt


@shared_task
def process_payment_attempt(payment_attempt_id):
    """
    Simulates payment processing asynchronously.

    This task reads a PaymentAttempt, checks its simulation_type,
    then updates both PaymentAttempt and Order status.
    """

    with transaction.atomic():
        payment_attempt = (
            PaymentAttempt.objects
            .select_for_update()
            .select_related("order")
            .get(id=payment_attempt_id)
        )

        order = payment_attempt.order

        if payment_attempt.status != PaymentStatus.PROCESSING:
            return {
                "payment_attempt_id": payment_attempt_id,
                "message": "Payment attempt is not in PROCESSING state.",
            }

        if order.status != OrderStatus.PAYMENT_PROCESSING:
            return {
                "payment_attempt_id": payment_attempt_id,
                "message": "Order is not in PAYMENT_PROCESSING state.",
            }

    # Simulate external payment gateway delay outside DB lock.
    time.sleep(3)

    with transaction.atomic():
        payment_attempt = (
            PaymentAttempt.objects
            .select_for_update()
            .select_related("order")
            .get(id=payment_attempt_id)
        )

        order = payment_attempt.order

        if payment_attempt.status != PaymentStatus.PROCESSING:
            return {
                "payment_attempt_id": payment_attempt_id,
                "message": "Payment attempt already processed.",
            }

        simulation_type = payment_attempt.simulation_type

        if simulation_type == PaymentSimulationType.SUCCESS:
            payment_attempt.status = PaymentStatus.SUCCESS
            payment_attempt.failure_reason = None
            order.status = OrderStatus.PAID

        elif simulation_type == PaymentSimulationType.FAILURE:
            payment_attempt.status = PaymentStatus.FAILED
            payment_attempt.failure_reason = "Payment failed by simulation."
            order.status = OrderStatus.PAYMENT_FAILED

        elif simulation_type == PaymentSimulationType.INSUFFICIENT_FUNDS:
            payment_attempt.status = PaymentStatus.FAILED
            payment_attempt.failure_reason = "Insufficient funds."
            order.status = OrderStatus.PAYMENT_FAILED

        elif simulation_type == PaymentSimulationType.TIMEOUT:
            payment_attempt.status = PaymentStatus.TIMEOUT
            payment_attempt.failure_reason = "Payment request timed out."
            order.status = OrderStatus.PAYMENT_FAILED

        else:
            payment_attempt.status = PaymentStatus.FAILED
            payment_attempt.failure_reason = "Unsupported payment simulation type."
            order.status = OrderStatus.PAYMENT_FAILED

        payment_attempt.save(
            update_fields=[
                "status",
                "failure_reason",
                "updated_at",
            ]
        )

        order.save(
            update_fields=[
                "status",
                "updated_at",
            ]
        )

    return {
        "payment_attempt_id": payment_attempt_id,
        "payment_status": payment_attempt.status,
        "order_id": order.id,
        "order_status": order.status,
    }