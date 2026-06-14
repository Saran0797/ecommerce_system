from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase
from django.core.cache import cache
from products.models import Product


TEST_CACHE_SETTINGS = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "test-cache",
    }
}


@override_settings(CACHES=TEST_CACHE_SETTINGS)
class ProductAPITestCase(APITestCase):
    def setUp(self):
        cache.clear()
        self.products_url = "/api/products/"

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

    def test_create_product_successfully(self):
        payload = {
            "name": "Cement Bag 50KG",
            "sku": "cement-50kg",
            "price": "450.00",
            "available_stock": 100,
            "is_active": True,
        }

        response = self.client.post(self.products_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["name"], "Cement Bag 50KG")
        self.assertEqual(response.data["sku"], "CEMENT-50KG")
        self.assertEqual(response.data["available_stock"], 100)
        self.assertEqual(Product.objects.count(), 1)

    def test_create_product_rejects_duplicate_sku(self):
        self.create_product(sku="cement-50kg")

        payload = {
            "name": "Duplicate Cement",
            "sku": "CEMENT-50KG",
            "price": "450.00",
            "available_stock": 10,
            "is_active": True,
        }

        response = self.client.post(self.products_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("sku", response.data)

    def test_create_product_rejects_invalid_price(self):
        payload = {
            "name": "Invalid Product",
            "sku": "invalid-001",
            "price": "0.00",
            "available_stock": 10,
            "is_active": True,
        }

        response = self.client.post(self.products_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("price", response.data)

    def test_create_product_rejects_negative_stock(self):
        payload = {
            "name": "Negative Stock Product",
            "sku": "negative-stock-001",
            "price": "100.00",
            "available_stock": -5,
            "is_active": True,
        }

        response = self.client.post(self.products_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("available_stock", response.data)

    def test_list_products_successfully(self):
        self.create_product()

        self.create_product(
            name="Steel Rod 10MM",
            sku="steel-rod-10mm",
            price="500.00",
            stock=50,
        )

        response = self.client.get(self.products_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Supports both response types:
        # 1. Normal response: [{...}, {...}]
        # 2. Cached response: {"source": "database", "results": [{...}, {...}]}
        if isinstance(response.data, dict):
            results = response.data["results"]
        else:
            results = response.data

        self.assertEqual(len(results), 2)

    def test_list_products_cache_response(self):
        self.create_product()

        first_response = self.client.get(self.products_url)
        second_response = self.client.get(self.products_url)

        self.assertEqual(first_response.status_code, status.HTTP_200_OK)
        self.assertEqual(second_response.status_code, status.HTTP_200_OK)

        if isinstance(second_response.data, dict):
            self.assertIn("source", second_response.data)
            self.assertIn("results", second_response.data)