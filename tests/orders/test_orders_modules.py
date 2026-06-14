from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITransactionTestCase

from common.choices import OrderStatus
from orders.models import Order
from products.models import Product


TEST_CACHE_SETTINGS = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "test-cache",
    }
}


@override_settings(CACHES=TEST_CACHE_SETTINGS)
class OrderAPITestCase(APITransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.orders_url = "/api/orders/"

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

    def test_create_order_successfully_and_reduce_stock(self):
        product = self.create_product(stock=100)

        response = self.create_order_api(
            product_id=product.id,
            quantity=2,
            key="order-key-001",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], OrderStatus.PENDING_PAYMENT)
        self.assertEqual(response.data["total_amount"], "900.00")
        self.assertEqual(Order.objects.count(), 1)

        product.refresh_from_db()
        self.assertEqual(product.available_stock, 98)

    def test_create_order_requires_idempotency_key(self):
        product = self.create_product()

        payload = {
            "customer_name": "Saran",
            "customer_email": "saran@example.com",
            "items": [
                {
                    "product_id": product.id,
                    "quantity": 1,
                }
            ],
        }

        response = self.client.post(self.orders_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("idempotency_key", response.data)

    def test_duplicate_order_request_returns_existing_order_without_reducing_stock_again(self):
        product = self.create_product(stock=100)

        first_response = self.create_order_api(
            product_id=product.id,
            quantity=2,
            key="duplicate-key-001",
        )

        second_response = self.create_order_api(
            product_id=product.id,
            quantity=2,
            key="duplicate-key-001",
        )

        self.assertEqual(first_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second_response.status_code, status.HTTP_200_OK)

        self.assertEqual(first_response.data["id"], second_response.data["id"])
        self.assertEqual(Order.objects.count(), 1)

        product.refresh_from_db()
        self.assertEqual(product.available_stock, 98)

    def test_create_order_rejects_insufficient_stock(self):
        product = self.create_product(stock=1)

        response = self.create_order_api(
            product_id=product.id,
            quantity=5,
            key="insufficient-stock-key-001",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("items", response.data)

        product.refresh_from_db()
        self.assertEqual(product.available_stock, 1)
        self.assertEqual(Order.objects.count(), 0)

    def test_create_order_rejects_invalid_product_id(self):
        response = self.create_order_api(
            product_id=9999,
            quantity=1,
            key="invalid-product-key-001",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("items", response.data)
        self.assertEqual(Order.objects.count(), 0)

    def test_create_order_rejects_zero_quantity(self):
        product = self.create_product(stock=100)

        response = self.create_order_api(
            product_id=product.id,
            quantity=0,
            key="zero-quantity-key-001",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("items", response.data)
        self.assertEqual(Order.objects.count(), 0)

    def test_get_order_detail_successfully(self):
        product = self.create_product()

        order_response = self.create_order_api(
            product_id=product.id,
            quantity=1,
            key="order-detail-key-001",
        )

        order_id = order_response.data["id"]

        response = self.client.get(f"/api/orders/{order_id}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], order_id)
        self.assertEqual(response.data["status"], OrderStatus.PENDING_PAYMENT)
        self.assertEqual(len(response.data["items"]), 1)

    def test_get_order_status_successfully(self):
        product = self.create_product()

        order_response = self.create_order_api(
            product_id=product.id,
            quantity=1,
            key="order-status-key-001",
        )

        order_id = order_response.data["id"]

        response = self.client.get(f"/api/orders/{order_id}/status/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], order_id)
        self.assertEqual(response.data["status"], OrderStatus.PENDING_PAYMENT)

    def test_create_order_with_multiple_products(self):
        product_1 = self.create_product(
            name="Cement Bag 50KG",
            sku="cement-50kg",
            price="450.00",
            stock=100,
        )
        product_2 = self.create_product(
            name="Steel Rod 10MM",
            sku="steel-rod-10mm",
            price="500.00",
            stock=50,
        )

        payload = {
            "customer_name": "Saran",
            "customer_email": "saran@example.com",
            "items": [
                {
                    "product_id": product_1.id,
                    "quantity": 2,
                },
                {
                    "product_id": product_2.id,
                    "quantity": 1,
                },
            ],
        }

        response = self.client.post(
            self.orders_url,
            payload,
            format="json",
            HTTP_IDEMPOTENCY_KEY="multi-product-order-key-001",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["total_amount"], "1400.00")
        self.assertEqual(len(response.data["items"]), 2)

        product_1.refresh_from_db()
        product_2.refresh_from_db()

        self.assertEqual(product_1.available_stock, 98)
        self.assertEqual(product_2.available_stock, 49)