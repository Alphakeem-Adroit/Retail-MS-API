from django.contrib import admin, messages
from django.db.models import Count
from django.utils.html import format_html

from .models import Category, Product, ProductImage
from django.utils import timezone


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "slug",
        "is_active",
        "product_count",
        "created_at",
        "updated_at",
    )

    list_filter = (
        "is_active",
        "created_at",
    )

    search_fields = (
        "name",
        "slug",
        "description",
    )

    prepopulated_fields = {
        "slug": ("name",),
    }

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = ("name",)

    list_per_page = 25

    actions = [
        "activate_categories",
        "deactivate_categories",
    ]

    fieldsets = (
        (
            "Category Information",
            {
                "fields": (
                    "name",
                    "slug",
                    "description",
                ),
            },
        ),
        (
            "Visibility",
            {
                "fields": (
                    "is_active",
                ),
            },
        ),
        (
            "Timestamps",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                ),
                "classes": ("collapse",),
            },
        ),
    )

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .annotate(
                total_products=Count("products")
            )
        )

    @admin.display(
        description="Products",
        ordering="total_products",
    )
    def product_count(self, obj):
        return obj.total_products

    @admin.action(
        description="Activate selected categories",
        permissions=["change"],
    )
    def activate_categories(self, request, queryset):
        updated = queryset.filter(
            is_active=False,
        ).update(
            is_active=True,
            updated_at=timezone.now(),
        )

        self.message_user(
            request,
            f"{updated} category(s) activated.",
            messages.SUCCESS,
        )

    @admin.action(
        description="Deactivate selected categories",
        permissions=["change"],
    )
    def deactivate_categories(self, request, queryset):
        updated = queryset.filter(
            is_active=True,
        ).update(
            is_active=False,
            updated_at=timezone.now(),
        )

        self.message_user(
            request,
            f"{updated} category(s) deactivated.",
            messages.SUCCESS,
        )


class ProductImageInline(admin.TabularInline):

    model = ProductImage

    extra = 1

    fields = (
        "image",
        "image_preview",
    )

    readonly_fields = (
        "image_preview",
    )

    @admin.display(description="Preview")
    def image_preview(self, obj):
        if obj and obj.image:
            return format_html(
                '<img src="{}" '
                'width="100" height="100" '
                'style="object-fit: contain; '
                'border-radius: 6px;" />',
                obj.image.url,
            )

        return "No image"


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "title",
        "category",
        "price",
        "status",
        "image_count",
        "created_at",
    )

    list_display_links = (
        "id",
        "title",
    )

    list_filter = (
        "category",
        "status",
        "created_at",
    )

    search_fields = (
        "title",
        "slug",
        "description",
        "category__name",
    )

    autocomplete_fields = (
        "category",
    )

    readonly_fields = (
        "slug",
        "created_at",
    )

    list_select_related = (
        "category",
    )

    ordering = (
        "-created_at",
        "-id",
    )

    list_per_page = 25

    date_hierarchy = "created_at"

    inlines = [
        ProductImageInline,
    ]

    actions = [
        "mark_as_available",
        "mark_as_sold_out",
    ]

    fieldsets = (
        (
            "Product Information",
            {
                "fields": (
                    "title",
                    "slug",
                    "description",
                    "category",
                ),
            },
        ),
        (
            "Pricing and Availability",
            {
                "fields": (
                    "price",
                    "status",
                ),
            },
        ),
        (
            "Timestamps",
            {
                "fields": (
                    "created_at",
                ),
                "classes": ("collapse",),
            },
        ),
    )

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("category")
            .annotate(
                total_images=Count("images")
            )
        )

    @admin.display(
        description="Images",
        ordering="total_images",
    )
    def image_count(self, obj):
        return obj.total_images

    @admin.action(
        description="Mark selected products as available",
        permissions=["change"],
    )
    def mark_as_available(self, request, queryset):
        updated = queryset.exclude(
            status=Product.Status.AVAILABLE,
        ).update(
            status=Product.Status.AVAILABLE,
        )

        self.message_user(
            request,
            f"{updated} product(s) marked as available.",
            messages.SUCCESS,
        )

    @admin.action(
        description="Mark selected products as sold out",
        permissions=["change"],
    )
    def mark_as_sold_out(self, request, queryset):
        updated = queryset.exclude(
            status=Product.Status.SOLD_OUT,
        ).update(
            status=Product.Status.SOLD_OUT,
        )

        self.message_user(
            request,
            f"{updated} product(s) marked as sold out.",
            messages.SUCCESS,
        )