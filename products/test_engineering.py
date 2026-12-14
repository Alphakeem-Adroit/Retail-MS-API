from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from rest_framework.test import APITestCase
from products.models import Category, Product, ProductImage


class EngineeringTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.category = Category.objects.create(name="Test", slug="test")
        self.url = reverse("product-list")

    def tearDown(self):
        cache.clear()

    def add_product(self, n):
        product = Product.objects.create(title=f"Product {n}", description="Test",
                                         price=100, category=self.category)
        ProductImage.objects.create(product=product, image=f"products/{n}.jpg")

    def test_query_count_does_not_grow_with_page_size(self):
        self.add_product(0)
        with CaptureQueriesContext(connection) as small:
            self.assertEqual(self.client.get(self.url).status_code, 200)
        for n in range(1, 10):
            self.add_product(n)
        with CaptureQueriesContext(connection) as large:
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(len(response.data["results"]), 10)
        self.assertEqual(len(small), len(large))

    def test_error_preserves_field_errors(self):
        response = self.client.get(self.url, {"min_price": "-1"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("min_price", response.data)
        self.assertEqual(response.data["error"]["status"], 400)

    def test_schema_available(self):
        self.assertEqual(self.client.get(reverse("schema")).status_code, 200)
