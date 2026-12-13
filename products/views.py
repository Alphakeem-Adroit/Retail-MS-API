from django.shortcuts import get_object_or_404

from django_filters.rest_framework import DjangoFilterBackend

from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .filters import ProductFilter
from .models import Category, Product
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
    lookup_field = "slug"

    def get_queryset(self):
        return Category.objects.filter(
            is_active=True,
        )


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Public product catalogue with search and filtering.
    """

    serializer_class = ProductSerializer
    permission_classes = [AllowAny]

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
    ]

    filterset_class = ProductFilter

    search_fields = [
        "title",
        "description",
        "category__name",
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