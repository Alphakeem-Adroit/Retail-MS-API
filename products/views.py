from django.shortcuts import get_object_or_404

from django_filters.rest_framework import DjangoFilterBackend

from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from drf_spectacular.utils import extend_schema

from .filters import ProductFilter
from .models import Category, Product
from .ordering import ProductOrderingFilter
from .pagination import ProductPagination
from .serializers import (
    CategorySerializer,
    ProductSerializer,
)


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Public API for browsing active product categories.
    """

    serializer_class = CategorySerializer
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "catalogue"
    lookup_field = "slug"

    def get_queryset(self):
        return Category.objects.filter(
            is_active=True,
        )


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Public product catalogue with search, filtering,
    sorting and pagination.
    """

    serializer_class = ProductSerializer
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "catalogue"

    pagination_class = ProductPagination

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        ProductOrderingFilter,
    ]

    filterset_class = ProductFilter

    search_fields = [
        "title",
        "description",
        "category__name",
    ]

    ordering_fields = [
        "price",
        "title",
        "created_at",
    ]

    ordering = [
        "-created_at",
        "-id",
    ]

    def get_queryset(self):
        return (
            Product.objects
            .filter(category__is_active=True)
            .select_related("category")
            .prefetch_related("images")
        )

    def filter_queryset(self, queryset):
        if self.action == "list":
            return super().filter_queryset(queryset)

        return queryset

    @extend_schema(responses=ProductSerializer, filters=False)
    @action(
        detail=False,
        methods=["get"],
        url_path=r"by-slug/(?P<slug>[-\w]+)",
        url_name="by-slug",
    )
    def by_slug(self, request, slug=None):
        product = get_object_or_404(
            self.get_queryset(),
            slug=slug,
        )

        serializer = self.get_serializer(product)

        return Response(serializer.data)
