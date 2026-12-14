from decimal import Decimal
from uuid import uuid4

from django.core.validators import MinValueValidator
from django.db import IntegrityError, models, router, transaction
from django.utils.text import slugify


class Category(models.Model):

    name = models.CharField(
        max_length=100,
        unique=True,
    )

    slug = models.SlugField(
        max_length=150,
        unique=True,
    )

    description = models.TextField(
        blank=True,
    )

    is_active = models.BooleanField(
        default=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class Product(models.Model):

    class Status(models.TextChoices):
        AVAILABLE = "available", "Available"
        SOLD_OUT = "sold_out", "Sold Out"

    title = models.CharField(
        max_length=255,
    )

    slug = models.SlugField(
        max_length=255,
        unique=True,
        blank=True,
        editable=False,
    )

    description = models.TextField()

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.00")),
        ],
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ["-created_at", "-id"]

        indexes = [
            models.Index(
                fields=["-created_at", "-id"],
                name="product_created_idx",
            ),
            models.Index(
                fields=["price", "-id"],
                name="product_price_idx",
            ),
            models.Index(
                fields=["category", "-created_at", "-id"],
                name="product_cat_created_idx",
            ),
            models.Index(
                fields=["status", "-created_at", "-id"],
                name="product_status_created_idx",
            ),
        ]

        constraints = [
            models.CheckConstraint(
                condition=models.Q(price__gte=0),
                name="product_price_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status__in=["available", "sold_out"]
                ),
                name="product_valid_status",
            ),
        ]

    def generate_unique_slug(self):
        base_slug = slugify(self.title) or "product"
        base_slug = base_slug[:242]

        slug = base_slug

        queryset = Product.objects.all()

        if self.pk:
            queryset = queryset.exclude(pk=self.pk)

        while queryset.filter(slug=slug).exists():
            suffix = uuid4().hex[:12]
            slug = f"{base_slug}-{suffix}"

        return slug

    def save(self, *args, **kwargs):
        if self.slug:
            return super().save(*args, **kwargs)

        using = kwargs.get("using") or router.db_for_write(type(self), instance=self)
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {"slug"}
        self.slug = self.generate_unique_slug()
        for attempt in range(3):
            try:
                with transaction.atomic(using=using):
                    return super().save(*args, **kwargs)
            except IntegrityError as exc:
                # MySQL duplicate-key error; only retry slug collisions.
                if (not exc.args or exc.args[0] != 1062
                        or "slug" not in str(exc).lower() or attempt == 2):
                    raise
                base = (slugify(self.title) or "product")[:242]
                self.slug = f"{base}-{uuid4().hex[:12]}"

    def __str__(self):
        return self.title


class ProductImage(models.Model):

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images",
    )

    image = models.ImageField(
        upload_to="products/",
    )

    def __str__(self):
        return f"Image for {self.product.title}"
