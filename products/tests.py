from decimal import Decimal

from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from .models import Product, ProductImage, Category

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.db.models.deletion import ProtectedError

from django.contrib.auth import get_user_model
from datetime import timedelta

from django.utils import timezone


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

        self.assertEqual(response.data["count"], 1)

        self.assertEqual(
            len(response.data["results"]),
            1,
        )

        self.assertEqual(
            response.data["results"][0]["title"],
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
            for product in response.data["results"]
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


class ProductFilterTests(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.laptops = Category.objects.create(
            name="Laptops",
            slug="laptops",
        )

        cls.accessories = Category.objects.create(
            name="Accessories",
            slug="accessories",
        )

        cls.hidden_category = Category.objects.create(
            name="Hidden Products",
            slug="hidden-products",
            is_active=False,
        )

        cls.dell = Product.objects.create(
            title="Dell Latitude 5420",
            description="Business laptop with 16GB RAM.",
            price=Decimal("450000.00"),
            category=cls.laptops,
            status=Product.Status.AVAILABLE,
        )

        cls.hp = Product.objects.create(
            title="HP EliteBook 840 G8",
            description="Portable business computer.",
            price=Decimal("550000.00"),
            category=cls.laptops,
            status=Product.Status.SOLD_OUT,
        )

        cls.mouse = Product.objects.create(
            title="Wireless Mouse",
            description="USB computer accessory.",
            price=Decimal("15000.00"),
            category=cls.accessories,
            status=Product.Status.AVAILABLE,
        )

        cls.hidden_product = Product.objects.create(
            title="Dell Hidden Laptop",
            description="Hidden catalogue product.",
            price=Decimal("300000.00"),
            category=cls.hidden_category,
        )

    def setUp(self):
        self.url = reverse("product-list")

    def assert_product_ids(self, response, expected_ids):
        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        actual_ids = {
            product["id"]
            for product in response.data["results"]
        }

        self.assertEqual(
            actual_ids,
            set(expected_ids),
        )

        self.assertEqual(
            response.data["count"],
            len(expected_ids),
        )

    def test_filter_by_category(self):
        response = self.client.get(
            self.url,
            {"category": "laptops"},
        )

        self.assert_product_ids(
            response,
            [self.dell.pk, self.hp.pk],
        )

    def test_filter_by_minimum_price(self):
        response = self.client.get(
            self.url,
            {"min_price": "450000"},
        )

        self.assert_product_ids(
            response,
            [self.dell.pk, self.hp.pk],
        )

    def test_filter_by_maximum_price(self):
        response = self.client.get(
            self.url,
            {"max_price": "450000"},
        )

        self.assert_product_ids(
            response,
            [self.dell.pk, self.mouse.pk],
        )

    def test_filter_by_price_range(self):
        response = self.client.get(
            self.url,
            {
                "min_price": "400000",
                "max_price": "500000",
            },
        )

        self.assert_product_ids(
            response,
            [self.dell.pk],
        )

    def test_filter_by_availability(self):
        response = self.client.get(
            self.url,
            {"status": "available"},
        )

        self.assert_product_ids(
            response,
            [self.dell.pk, self.mouse.pk],
        )

    def test_search_by_title(self):
        response = self.client.get(
            self.url,
            {"search": "Dell"},
        )

        self.assert_product_ids(
            response,
            [self.dell.pk],
        )

    def test_search_by_description(self):
        response = self.client.get(
            self.url,
            {"search": "16GB RAM"},
        )

        self.assert_product_ids(
            response,
            [self.dell.pk],
        )

    def test_search_by_category_name(self):
        response = self.client.get(
            self.url,
            {"search": "Accessories"},
        )

        self.assert_product_ids(
            response,
            [self.mouse.pk],
        )

    def test_search_is_case_insensitive(self):
        response = self.client.get(
            self.url,
            {"search": "dELL"},
        )

        self.assert_product_ids(
            response,
            [self.dell.pk],
        )

    def test_combined_filters(self):
        response = self.client.get(
            self.url,
            {
                "category": "laptops",
                "min_price": "400000",
                "max_price": "600000",
                "status": "available",
                "search": "Dell",
            },
        )

        self.assert_product_ids(
            response,
            [self.dell.pk],
        )

    def test_invalid_price_returns_400(self):
        response = self.client.get(
            self.url,
            {"min_price": "invalid"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_negative_price_returns_400(self):
        response = self.client.get(
            self.url,
            {"min_price": "-100"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_invalid_price_range_returns_400(self):
        response = self.client.get(
            self.url,
            {
                "min_price": "600000",
                "max_price": "100000",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn(
            "max_price",
            response.data,
        )

    def test_invalid_status_returns_400(self):
        response = self.client.get(
            self.url,
            {"status": "invalid"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_unknown_category_returns_empty_list(self):
        response = self.client.get(
            self.url,
            {"category": "unknown-category"},
        )

        self.assert_product_ids(
            response,
            [],
        )

    def test_unmatched_search_returns_empty_list(self):
        response = self.client.get(
            self.url,
            {"search": "nonexistent-product"},
        )

        self.assert_product_ids(
            response,
            [],
        )

    def test_inactive_category_products_remain_hidden(self):
        response = self.client.get(
            self.url,
            {"category": "hidden-products"},
        )

        self.assert_product_ids(
            response,
            [],
        )

    def test_detail_lookup_ignores_catalogue_filters(self):
        response = self.client.get(
            reverse(
                "product-detail",
                kwargs={"pk": self.dell.pk},
            ),
            {"status": "sold_out"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            self.dell.pk,
        )


class ProductPaginationOrderingTests(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(
            name="Laptops",
            slug="laptops",
        )

        cls.products = []

        for number in range(1, 26):
            product = Product.objects.create(
                title=f"Laptop {number:02d}",
                description="Business laptop.",
                price=Decimal(number * 10000),
                category=cls.category,
            )

            cls.products.append(product)

    def setUp(self):
        self.url = reverse("product-list")

    def test_default_page_size(self):
        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data["count"], 25)

        self.assertEqual(
            len(response.data["results"]),
            20,
        )

        self.assertIsNotNone(response.data["next"])
        self.assertIsNone(response.data["previous"])

    def test_second_page(self):
        response = self.client.get(
            self.url,
            {"page": 2},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            len(response.data["results"]),
            5,
        )

        self.assertIsNone(response.data["next"])
        self.assertIsNotNone(response.data["previous"])

    def test_custom_page_size(self):
        response = self.client.get(
            self.url,
            {"page_size": 5},
        )

        self.assertEqual(
            len(response.data["results"]),
            5,
        )

    def test_maximum_page_size(self):
        for number in range(26, 106):
            Product.objects.create(
                title=f"Laptop {number:03d}",
                description="Business laptop.",
                price=Decimal("100000.00"),
                category=self.category,
            )

        response = self.client.get(
            self.url,
            {"page_size": 500},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data["count"], 105)

        self.assertEqual(
            len(response.data["results"]),
            100,
        )

    def test_invalid_page_returns_404(self):
        response = self.client.get(
            self.url,
            {"page": 999},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_ordering_by_lowest_price(self):
        response = self.client.get(
            self.url,
            {"ordering": "price"},
        )

        prices = [
            Decimal(product["price"])
            for product in response.data["results"]
        ]

        self.assertEqual(prices, sorted(prices))

    def test_ordering_by_highest_price(self):
        response = self.client.get(
            self.url,
            {"ordering": "-price"},
        )

        prices = [
            Decimal(product["price"])
            for product in response.data["results"]
        ]

        self.assertEqual(
            prices,
            sorted(prices, reverse=True),
        )

    def test_ordering_by_title(self):
        response = self.client.get(
            self.url,
            {"ordering": "title"},
        )

        titles = [
            product["title"]
            for product in response.data["results"]
        ]

        self.assertEqual(titles, sorted(titles))

    def test_reverse_title_ordering(self):
        response = self.client.get(
            self.url,
            {"ordering": "-title"},
        )

        titles = [
            product["title"]
            for product in response.data["results"]
        ]

        self.assertEqual(
            titles,
            sorted(titles, reverse=True),
        )

    def test_default_ordering_is_newest_first(self):
        response = self.client.get(self.url)

        expected_ids = list(
            Product.objects.order_by(
                "-created_at",
                "-id",
            ).values_list("id", flat=True)[:20]
        )

        actual_ids = [
            product["id"]
            for product in response.data["results"]
        ]

        self.assertEqual(actual_ids, expected_ids)

    def test_oldest_products_first(self):
        response = self.client.get(
            self.url,
            {"ordering": "created_at"},
        )

        expected_ids = list(
            Product.objects.order_by(
                "created_at",
                "-id",
            ).values_list("id", flat=True)[:20]
        )

        actual_ids = [
            product["id"]
            for product in response.data["results"]
        ]

        self.assertEqual(actual_ids, expected_ids)

    def test_equal_prices_have_deterministic_order(self):
        Product.objects.update(
            price=Decimal("100000.00")
        )

        response = self.client.get(
            self.url,
            {"ordering": "price"},
        )

        actual_ids = [
            product["id"]
            for product in response.data["results"]
        ]

        expected_ids = sorted(
            [product.pk for product in self.products],
            reverse=True,
        )[:20]

        self.assertEqual(actual_ids, expected_ids)

    def test_pages_do_not_contain_duplicate_products(self):
        Product.objects.update(
            price=Decimal("100000.00")
        )

        first_page = self.client.get(
            self.url,
            {
                "ordering": "price",
                "page": 1,
            },
        )

        second_page = self.client.get(
            self.url,
            {
                "ordering": "price",
                "page": 2,
            },
        )

        first_ids = {
            product["id"]
            for product in first_page.data["results"]
        }

        second_ids = {
            product["id"]
            for product in second_page.data["results"]
        }

        self.assertFalse(
            first_ids.intersection(second_ids)
        )

        self.assertEqual(
            len(first_ids.union(second_ids)),
            25,
        )

    def test_filtering_sorting_and_pagination_work_together(self):
        response = self.client.get(
            self.url,
            {
                "category": "laptops",
                "min_price": "100000",
                "max_price": "200000",
                "ordering": "-price",
                "page_size": 3,
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data["count"], 11)

        prices = [
            Decimal(product["price"])
            for product in response.data["results"]
        ]

        self.assertEqual(
            prices,
            [
                Decimal("200000.00"),
                Decimal("190000.00"),
                Decimal("180000.00"),
            ],
        )

    def test_unsupported_ordering_uses_default(self):
        response = self.client.get(
            self.url,
            {"ordering": "unsupported_field"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        expected_ids = list(
            Product.objects.order_by(
                "-created_at",
                "-id",
            ).values_list("id", flat=True)[:20]
        )

        actual_ids = [
            product["id"]
            for product in response.data["results"]
        ]

        self.assertEqual(actual_ids, expected_ids)


class CatalogueAdminTests(APITestCase):

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()

        cls.admin_user = User.objects.create_superuser(
            username="catalogue_admin",
            email="admin@example.com",
            password="AdminTestPassword123!",
        )

        cls.regular_user = User.objects.create_user(
            username="regular_user",
            email="user@example.com",
            password="UserTestPassword123!",
        )

        cls.category = Category.objects.create(
            name="Laptops",
            slug="laptops",
        )

        cls.product = Product.objects.create(
            title="Dell Latitude 5420",
            description="Business laptop.",
            price=Decimal("450000.00"),
            category=cls.category,
            status=Product.Status.AVAILABLE,
        )

        cls.image = ProductImage.objects.create(
            product=cls.product,
            image="products/dell-latitude.jpg",
        )

    def setUp(self):
        self.client.force_login(self.admin_user)

        self.product_admin_url = reverse(
            "admin:products_product_changelist"
        )

        self.category_admin_url = reverse(
            "admin:products_category_changelist"
        )

    def test_admin_can_access_product_list(self):
        response = self.client.get(
            self.product_admin_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertContains(
            response,
            self.product.title,
        )

    def test_admin_can_access_category_list(self):
        response = self.client.get(
            self.category_admin_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertContains(
            response,
            self.category.name,
        )

    def test_admin_can_access_product_edit_page(self):
        response = self.client.get(
            reverse(
                "admin:products_product_change",
                args=[self.product.pk],
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertContains(
            response,
            self.product.slug,
        )

    def test_admin_can_mark_product_as_sold_out(self):
        response = self.client.post(
            self.product_admin_url,
            {
                "action": "mark_as_sold_out",
                "_selected_action": [
                    self.product.pk,
                ],
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_302_FOUND,
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.status,
            Product.Status.SOLD_OUT,
        )

    def test_admin_can_mark_product_as_available(self):
        Product.objects.filter(
            pk=self.product.pk,
        ).update(
            status=Product.Status.SOLD_OUT,
        )

        response = self.client.post(
            self.product_admin_url,
            {
                "action": "mark_as_available",
                "_selected_action": [
                    self.product.pk,
                ],
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_302_FOUND,
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.status,
            Product.Status.AVAILABLE,
        )

    def test_admin_can_deactivate_category(self):
        response = self.client.post(
            self.category_admin_url,
            {
                "action": "deactivate_categories",
                "_selected_action": [
                    self.category.pk,
                ],
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_302_FOUND,
        )

        self.category.refresh_from_db()

        self.assertFalse(
            self.category.is_active,
        )

    def test_admin_can_activate_category(self):
        Category.objects.filter(
            pk=self.category.pk,
        ).update(
            is_active=False,
        )

        response = self.client.post(
            self.category_admin_url,
            {
                "action": "activate_categories",
                "_selected_action": [
                    self.category.pk,
                ],
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_302_FOUND,
        )

        self.category.refresh_from_db()

        self.assertTrue(
            self.category.is_active,
        )

    def test_deactivated_category_hides_public_products(self):
        self.client.post(
            self.category_admin_url,
            {
                "action": "deactivate_categories",
                "_selected_action": [
                    self.category.pk,
                ],
            },
        )

        response = self.client.get(
            reverse("product-list"),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["count"],
            0,
        )

    def test_anonymous_user_cannot_access_admin(self):
        self.client.logout()

        response = self.client.get(
            self.product_admin_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_302_FOUND,
        )

        self.assertIn(
            reverse("admin:login"),
            response.url,
        )

    def test_regular_user_cannot_access_admin(self):
        self.client.force_login(
            self.regular_user,
        )

        response = self.client.get(
            self.product_admin_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_302_FOUND,
        )

        self.assertIn(
            reverse("admin:login"),
            response.url,
        )

        def test_category_deactivation_updates_timestamp(self):
            previous_timestamp = timezone.now() - timedelta(days=1)

            Category.objects.filter(
                pk=self.category.pk,
            ).update(
                updated_at=previous_timestamp,
            )

            response = self.client.post(
                self.category_admin_url,
                {
                    "action": "deactivate_categories",
                    "_selected_action": [self.category.pk],
                },
            )

            self.assertEqual(
                response.status_code,
                status.HTTP_302_FOUND,
            )

            self.category.refresh_from_db()

            self.assertFalse(self.category.is_active)

            self.assertGreater(
                self.category.updated_at,
                previous_timestamp,
            )

        def test_category_activation_updates_timestamp(self):
            previous_timestamp = timezone.now() - timedelta(days=1)

            Category.objects.filter(
                pk=self.category.pk,
            ).update(
                is_active=False,
                updated_at=previous_timestamp,
            )

            response = self.client.post(
                self.category_admin_url,
                {
                    "action": "activate_categories",
                    "_selected_action": [self.category.pk],
                },
            )

            self.assertEqual(
                response.status_code,
                status.HTTP_302_FOUND,
            )

            self.category.refresh_from_db()

            self.assertTrue(self.category.is_active)

            self.assertGreater(
                self.category.updated_at,
                previous_timestamp,
            )