from decimal import Decimal

from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from .models import Product, ProductImage, Category

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.db.models.deletion import ProtectedError


class ProductAPITests(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(
            name="Laptops",
            slug="laptops",
        )

        cls.product = Product.objects.create(
            title="Dell Latitude 5420",
            description="Business laptop with 16GB RAM.",
            price=Decimal("450000.00"),
            category=cls.category,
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
        self.category = Category.objects.create(
            name="Laptops",
            slug="laptops",
        )

        self.product_data = {
            "title": "HP EliteBook 840 G8",
            "description": "Business laptop with 16GB RAM.",
            "price": Decimal("450000.00"),
            "category": self.category,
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


class CategoryAPITests(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.active_category = Category.objects.create(
            name="Laptops",
            slug="laptops",
        )

        cls.inactive_category = Category.objects.create(
            name="Accessories",
            slug="accessories",
            is_active=False,
        )

        cls.active_product = Product.objects.create(
            title="Dell Latitude 5420",
            description="Business laptop.",
            price=Decimal("450000.00"),
            category=cls.active_category,
        )

        cls.hidden_product = Product.objects.create(
            title="Wireless Mouse",
            description="Computer accessory.",
            price=Decimal("15000.00"),
            category=cls.inactive_category,
        )

    def test_public_can_list_active_categories(self):
        response = self.client.get(
            reverse("category-list")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 1)

        self.assertEqual(
            response.data[0]["slug"],
            "laptops",
        )

    def test_public_can_retrieve_category_by_slug(self):
        response = self.client.get(
            reverse(
                "category-detail",
                kwargs={"slug": "laptops"},
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["name"],
            "Laptops",
        )

    def test_inactive_category_returns_404(self):
        response = self.client.get(
            reverse(
                "category-detail",
                kwargs={"slug": "accessories"},
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_products_in_inactive_categories_are_hidden(self):
        response = self.client.get(
            reverse("product-list")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        product_ids = [
            product["id"]
            for product in response.data
        ]

        self.assertIn(
            self.active_product.pk,
            product_ids,
        )

        self.assertNotIn(
            self.hidden_product.pk,
            product_ids,
        )

    def test_hidden_product_detail_returns_404(self):
        response = self.client.get(
            reverse(
                "product-detail",
                kwargs={"pk": self.hidden_product.pk},
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_reactivating_category_restores_product_visibility(self):
        self.inactive_category.is_active = True

        self.inactive_category.save(
            update_fields=["is_active"]
        )

        response = self.client.get(
            reverse(
                "product-detail",
                kwargs={"pk": self.hidden_product.pk},
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_product_response_includes_category_details(self):
        response = self.client.get(
            reverse(
                "product-detail",
                kwargs={"pk": self.active_product.pk},
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["category"]["slug"],
            "laptops",
        )

    def test_referenced_category_cannot_be_deleted(self):
        with self.assertRaises(ProtectedError):
            self.active_category.delete()

    def test_public_cannot_create_category(self):
        response = self.client.post(
            reverse("category-list"),
            {
                "name": "Unauthorized Category",
                "slug": "unauthorized-category",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_public_cannot_delete_category(self):
        response = self.client.delete(
            reverse(
                "category-detail",
                kwargs={"slug": "laptops"},
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )


class ProductSlugTests(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(
            name="Laptops",
            slug="laptops",
        )

        cls.product = Product.objects.create(
            title="Dell Latitude 5420",
            description="Business laptop.",
            price=Decimal("450000.00"),
            category=cls.category,
        )

    def test_slug_is_generated_automatically(self):
        self.assertEqual(
            self.product.slug,
            "dell-latitude-5420",
        )

    def test_duplicate_titles_generate_unique_slugs(self):
        second_product = Product.objects.create(
            title=self.product.title,
            description="Another laptop.",
            price=Decimal("460000.00"),
            category=self.category,
        )

        self.assertNotEqual(
            self.product.slug,
            second_product.slug,
        )

        self.assertTrue(
            second_product.slug.startswith(
                "dell-latitude-5420-"
            )
        )

    def test_slug_remains_stable_when_title_changes(self):
        original_slug = self.product.slug

        self.product.title = "Updated Dell Latitude"
        self.product.save()

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.slug,
            original_slug,
        )

    def test_product_can_be_retrieved_by_slug(self):
        response = self.client.get(
            reverse(
                "product-by-slug",
                kwargs={"slug": self.product.slug},
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            self.product.pk,
        )

    def test_nonexistent_slug_returns_404(self):
        response = self.client.get(
            reverse(
                "product-by-slug",
                kwargs={"slug": "nonexistent-product"},
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_inactive_category_product_slug_returns_404(self):
        self.category.is_active = False

        self.category.save(
            update_fields=["is_active"]
        )

        response = self.client.get(
            reverse(
                "product-by-slug",
                kwargs={"slug": self.product.slug},
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_product_id_lookup_remains_available(self):
        response = self.client.get(
            reverse(
                "product-detail",
                kwargs={"pk": self.product.pk},
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["slug"],
            self.product.slug,
        )

    def test_duplicate_slug_violates_database_constraint(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Product.objects.create(
                    title="Another laptop",
                    slug=self.product.slug,
                    description="Test product.",
                    price=Decimal("300000.00"),
                    category=self.category,
                )