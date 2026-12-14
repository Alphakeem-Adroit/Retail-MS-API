from time import perf_counter
from django.core.management.base import BaseCommand
from products.models import Product


class Command(BaseCommand):
    help = "Read-only catalogue query plans and timings on existing data"

    def handle(self, *args, **options):
        base = Product.objects.filter(category__is_active=True)
        cases = {
            "newest": base.order_by("-created_at", "-id"),
            "price": base.filter(price__gte=100).order_by("price", "-id"),
            "available": base.filter(status="available").order_by("-created_at", "-id"),
        }
        for name, qs in cases.items():
            qs = qs.select_related("category").prefetch_related("images")[:20]
            self.stdout.write(f"{name}:\n{qs.explain()}")
            start = perf_counter()
            rows = list(qs)
            self.stdout.write(f"{len(rows)} rows; {(perf_counter()-start)*1000:.2f} ms")
