from decimal import Decimal

from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from .models import Product, ProductImage

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase


class ProductAPITests(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.product = Product.objects.create(
            title="Dell Latitude 5420",
            description="Business laptop with 16GB RAM.",
            price=Decimal("450000.00"),
            category="Laptops",
            status=Product.Status.AVAILABLE,
        )

        cls.image = ProductImage.objects.create(
            product=cls.product,
            image="products/dell-latitude.jpg",
        )

    def setUp(self):
        self.list_url = reverse("product-list")

        self.detail_url = reverse(
            "product-detail",
            kwargs={"pk": self.product.pk},
        )

    def test_public_can_list_products(self):
        response = self.client.get(self.list_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 1)

        self.assertEqual(
            response.data[0]["title"],
            self.product.title,
        )

    def test_public_can_retrieve_product(self):
        response = self.client.get(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            self.product.pk,
        )

    def test_product_response_includes_images(self):
        response = self.client.get(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            len(response.data["images"]),
            1,
        )

        self.assertEqual(
            response.data["images"][0]["id"],
            self.image.pk,
        )

    def test_nonexistent_product_returns_404(self):
        url = reverse(
            "product-detail",
            kwargs={"pk": 999999},
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_public_cannot_create_product(self):
        response = self.client.post(
            self.list_url,
            {
                "title": "Unauthorized product",
                "description": "Test product",
                "price": "10000.00",
                "category": "Laptops",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

        self.assertEqual(Product.objects.count(), 1)

    def test_public_cannot_replace_product(self):
        response = self.client.put(
            self.detail_url,
            {"title": "Modified product"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_public_cannot_update_product(self):
        response = self.client.patch(
            self.detail_url,
            {"title": "Modified product"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.title,
            "Dell Latitude 5420",
        )

    def test_public_cannot_delete_product(self):
        response = self.client.delete(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

        self.assertTrue(
            Product.objects.filter(
                pk=self.product.pk,
            ).exists()
        )


class ProductModelTests(TestCase):

    def setUp(self):
        self.product_data = {
            "title": "HP EliteBook 840 G8",
            "description": "Business laptop with 16GB RAM.",
            "price": Decimal("450000.00"),
            "category": "Laptops",
        }

    def test_product_default_status(self):
        product = Product.objects.create(
            **self.product_data
        )

        self.assertEqual(
            product.status,
            Product.Status.AVAILABLE,
        )

    def test_product_string_representation(self):
        product = Product.objects.create(
            **self.product_data
        )

        self.assertEqual(
            str(product),
            "HP EliteBook 840 G8",
        )

    def test_negative_price_fails_model_validation(self):
        self.product_data["price"] = Decimal("-100.00")

        product = Product(**self.product_data)

        with self.assertRaises(ValidationError) as context:
            product.full_clean()

        self.assertIn(
            "price",
            context.exception.message_dict,
        )

    def test_negative_price_violates_database_constraint(self):
        self.product_data["price"] = Decimal("-100.00")

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Product.objects.create(
                    **self.product_data
                )

    def test_invalid_status_violates_database_constraint(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Product.objects.create(
                    **self.product_data,
                    status="invalid",
                )

    def test_product_deletion_cascades_to_images(self):
        product = Product.objects.create(
            **self.product_data
        )

        image = ProductImage.objects.create(
            product=product,
            image="products/hp-elitebook.jpg",
        )

        image_id = image.pk

        product.delete()

        self.assertFalse(
            ProductImage.objects.filter(
                pk=image_id
            ).exists()
        )