from unittest.mock import patch

from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITransactionTestCase

from common.choices import OrderStatus, PaymentStatus
from orders.models import Order
from payments.models import PaymentAttempt
from payments.tasks import process_payment_attempt
from products.models import Product


TEST_CACHE_SETTINGS = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "test-cache",
    }
}


@override_settings(
    CACHES=TEST_CACHE_SETTINGS,
    CELERY_TASK_ALWAYS_EAGER=True,
    CELERY_TASK_EAGER_PROPAGATES=True,
)
class PaymentAPITestCase(APITransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.orders_url = "/api/orders/"
        self.payment_initiate_url = "/api/payments/initiate/"

    def create_product(
        self,
        name="Cement Bag 50KG",
        sku="cement-50kg",
        price="450.00",
        stock=100,
        is_active=True,
    ):
        return Product.objects.create(
            name=name,
            sku=sku,
            price=price,
            available_stock=stock,
            is_active=is_active,
        )

    def create_order_api(self, product_id, quantity=1, key="order-key-test-001"):
        payload = {
            "customer_name": "Saran",
            "customer_email": "saran@example.com",
            "items": [
                {
                    "product_id": product_id,
                    "quantity": quantity,
                }
            ],
        }

        return self.client.post(
            self.orders_url,
            payload,
            format="json",
            HTTP_IDEMPOTENCY_KEY=key,
        )

    def run_payment_task_immediately(self, payment_attempt_id):
        """
        Runs the Celery payment task synchronously during tests.
        This avoids needing a real Redis/Celery worker while testing.
        """
        return process_payment_attempt.run(payment_attempt_id)

    def test_payment_success_marks_order_as_paid(self):
        product = self.create_product()

        order_response = self.create_order_api(
            product_id=product.id,
            quantity=1,
            key="payment-success-key-001",
        )

        order_id = order_response.data["id"]

        payload = {
            "order_id": order_id,
            "simulation_type": "success",
            "payment_method": "CARD",
        }

        with patch("payments.tasks.time.sleep", return_value=None):
            with patch(
                "payments.services.process_payment_attempt.delay",
                side_effect=self.run_payment_task_immediately,
            ):
                response = self.client.post(
                    self.payment_initiate_url,
                    payload,
                    format="json",
                )

        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)

        order = Order.objects.get(id=order_id)
        payment_attempt = PaymentAttempt.objects.get(order_id=order_id)

        self.assertEqual(order.status, OrderStatus.PAID)
        self.assertEqual(payment_attempt.status, PaymentStatus.SUCCESS)
        self.assertIsNone(payment_attempt.failure_reason)

    def test_payment_failure_marks_order_as_payment_failed(self):
        product = self.create_product()

        order_response = self.create_order_api(
            product_id=product.id,
            quantity=1,
            key="payment-failure-key-001",
        )

        order_id = order_response.data["id"]

        payload = {
            "order_id": order_id,
            "simulation_type": "failure",
            "payment_method": "CARD",
        }

        with patch("payments.tasks.time.sleep", return_value=None):
            with patch(
                "payments.services.process_payment_attempt.delay",
                side_effect=self.run_payment_task_immediately,
            ):
                response = self.client.post(
                    self.payment_initiate_url,
                    payload,
                    format="json",
                )

        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)

        order = Order.objects.get(id=order_id)
        payment_attempt = PaymentAttempt.objects.get(order_id=order_id)

        self.assertEqual(order.status, OrderStatus.PAYMENT_FAILED)
        self.assertEqual(payment_attempt.status, PaymentStatus.FAILED)
        self.assertEqual(
            payment_attempt.failure_reason,
            "Payment failed by simulation.",
        )

    def test_payment_insufficient_funds_marks_order_as_payment_failed(self):
        product = self.create_product()

        order_response = self.create_order_api(
            product_id=product.id,
            quantity=1,
            key="payment-insufficient-key-001",
        )

        order_id = order_response.data["id"]

        payload = {
            "order_id": order_id,
            "simulation_type": "insufficient_funds",
            "payment_method": "CARD",
        }

        with patch("payments.tasks.time.sleep", return_value=None):
            with patch(
                "payments.services.process_payment_attempt.delay",
                side_effect=self.run_payment_task_immediately,
            ):
                response = self.client.post(
                    self.payment_initiate_url,
                    payload,
                    format="json",
                )

        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)

        order = Order.objects.get(id=order_id)
        payment_attempt = PaymentAttempt.objects.get(order_id=order_id)

        self.assertEqual(order.status, OrderStatus.PAYMENT_FAILED)
        self.assertEqual(payment_attempt.status, PaymentStatus.FAILED)
        self.assertEqual(payment_attempt.failure_reason, "Insufficient funds.")

    def test_payment_timeout_marks_payment_as_timeout(self):
        product = self.create_product()

        order_response = self.create_order_api(
            product_id=product.id,
            quantity=1,
            key="payment-timeout-key-001",
        )

        order_id = order_response.data["id"]

        payload = {
            "order_id": order_id,
            "simulation_type": "timeout",
            "payment_method": "UPI",
        }

        with patch("payments.tasks.time.sleep", return_value=None):
            with patch(
                "payments.services.process_payment_attempt.delay",
                side_effect=self.run_payment_task_immediately,
            ):
                response = self.client.post(
                    self.payment_initiate_url,
                    payload,
                    format="json",
                )

        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)

        order = Order.objects.get(id=order_id)
        payment_attempt = PaymentAttempt.objects.get(order_id=order_id)

        self.assertEqual(order.status, OrderStatus.PAYMENT_FAILED)
        self.assertEqual(payment_attempt.status, PaymentStatus.TIMEOUT)
        self.assertEqual(
            payment_attempt.failure_reason,
            "Payment request timed out.",
        )

    def test_paid_order_cannot_be_paid_again(self):
        product = self.create_product()

        order_response = self.create_order_api(
            product_id=product.id,
            quantity=1,
            key="paid-order-key-001",
        )

        order_id = order_response.data["id"]

        success_payload = {
            "order_id": order_id,
            "simulation_type": "success",
            "payment_method": "CARD",
        }

        with patch("payments.tasks.time.sleep", return_value=None):
            with patch(
                "payments.services.process_payment_attempt.delay",
                side_effect=self.run_payment_task_immediately,
            ):
                first_response = self.client.post(
                    self.payment_initiate_url,
                    success_payload,
                    format="json",
                )

        self.assertEqual(first_response.status_code, status.HTTP_202_ACCEPTED)

        second_response = self.client.post(
            self.payment_initiate_url,
            success_payload,
            format="json",
        )

        self.assertEqual(second_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("order", second_response.data)
        self.assertEqual(PaymentAttempt.objects.filter(order_id=order_id).count(), 1)

    def test_failed_order_can_retry_payment_successfully(self):
        product = self.create_product()

        order_response = self.create_order_api(
            product_id=product.id,
            quantity=1,
            key="retry-payment-key-001",
        )

        order_id = order_response.data["id"]

        failure_payload = {
            "order_id": order_id,
            "simulation_type": "failure",
            "payment_method": "CARD",
        }

        success_payload = {
            "order_id": order_id,
            "simulation_type": "success",
            "payment_method": "CARD",
        }

        with patch("payments.tasks.time.sleep", return_value=None):
            with patch(
                "payments.services.process_payment_attempt.delay",
                side_effect=self.run_payment_task_immediately,
            ):
                failure_response = self.client.post(
                    self.payment_initiate_url,
                    failure_payload,
                    format="json",
                )

        self.assertEqual(failure_response.status_code, status.HTTP_202_ACCEPTED)

        order = Order.objects.get(id=order_id)
        self.assertEqual(order.status, OrderStatus.PAYMENT_FAILED)

        with patch("payments.tasks.time.sleep", return_value=None):
            with patch(
                "payments.services.process_payment_attempt.delay",
                side_effect=self.run_payment_task_immediately,
            ):
                retry_response = self.client.post(
                    self.payment_initiate_url,
                    success_payload,
                    format="json",
                )

        self.assertEqual(retry_response.status_code, status.HTTP_202_ACCEPTED)

        order.refresh_from_db()
        self.assertEqual(order.status, OrderStatus.PAID)
        self.assertEqual(PaymentAttempt.objects.filter(order_id=order_id).count(), 2)

    def test_payment_rejects_invalid_order_id(self):
        payload = {
            "order_id": 9999,
            "simulation_type": "success",
            "payment_method": "CARD",
        }

        response = self.client.post(
            self.payment_initiate_url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("order_id", response.data)

    def test_payment_rejects_invalid_simulation_type(self):
        product = self.create_product()

        order_response = self.create_order_api(
            product_id=product.id,
            quantity=1,
            key="invalid-simulation-key-001",
        )

        order_id = order_response.data["id"]

        payload = {
            "order_id": order_id,
            "simulation_type": "wrong_type",
            "payment_method": "CARD",
        }

        response = self.client.post(
            self.payment_initiate_url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("simulation_type", response.data)

    def test_payment_rejects_invalid_payment_method(self):
        product = self.create_product()

        order_response = self.create_order_api(
            product_id=product.id,
            quantity=1,
            key="invalid-method-key-001",
        )

        order_id = order_response.data["id"]

        payload = {
            "order_id": order_id,
            "simulation_type": "success",
            "payment_method": "INVALID_METHOD",
        }

        response = self.client.post(
            self.payment_initiate_url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("payment_method", response.data)