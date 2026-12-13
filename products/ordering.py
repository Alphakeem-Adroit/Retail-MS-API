from rest_framework.filters import OrderingFilter


class ProductOrderingFilter(OrderingFilter):

    def get_ordering(self, request, queryset, view):
        ordering = super().get_ordering(
            request,
            queryset,
            view,
        )

        ordering = list(
            ordering or ["-created_at"]
        )

        ordered_fields = {
            field.lstrip("-")
            for field in ordering
        }

        if "id" not in ordered_fields:
            ordering.append("-id")

        return ordering