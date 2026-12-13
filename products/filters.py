from decimal import Decimal

import django_filters
from django import forms

from .models import Product


class ProductFilterForm(forms.Form):

    def clean(self):
        cleaned_data = super().clean()

        min_price = cleaned_data.get("min_price")
        max_price = cleaned_data.get("max_price")

        if (
            min_price is not None
            and max_price is not None
            and min_price > max_price
        ):
            self.add_error(
                "max_price",
                "Maximum price must be greater than or equal to minimum price.",
            )

        return cleaned_data


class ProductFilter(django_filters.FilterSet):

    category = django_filters.CharFilter(
        field_name="category__slug",
        lookup_expr="exact",
    )

    min_price = django_filters.NumberFilter(
        field_name="price",
        lookup_expr="gte",
        min_value=Decimal("0.00"),
        max_digits=10,
        decimal_places=2,
    )

    max_price = django_filters.NumberFilter(
        field_name="price",
        lookup_expr="lte",
        min_value=Decimal("0.00"),
        max_digits=10,
        decimal_places=2,
    )

    status = django_filters.ChoiceFilter(
        choices=Product.Status.choices,
    )

    class Meta:
        model = Product

        fields = [
            "category",
            "min_price",
            "max_price",
            "status",
        ]

        form = ProductFilterForm