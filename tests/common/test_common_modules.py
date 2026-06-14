from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITransactionTestCase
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
class AssignmentAPITestCase(APITransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.products_url = "/api/products/"
        self.orders_url = "/api/orders/"
        self.payment_initiate_url = "/api/payments/initiate/"
        self.health_url = "/api/health/"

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
        Runs Celery task synchronously during tests.
        This avoids needing a real Celery worker while testing the API flow.
        """
        return process_payment_attempt.run(payment_attempt_id)

    def test_health_check_api(self):
        response = self.client.get(self.health_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("status", response.data)
        self.assertIn("database", response.data)
        self.assertIn("cache", response.data)