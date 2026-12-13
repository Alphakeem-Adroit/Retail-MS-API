from django.contrib import admin

from .models import Category, Product, ProductImage


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "slug",
        "is_active",
        "created_at",
        "updated_at",
    )

    list_filter = (
        "is_active",
    )

    search_fields = (
        "title",
        "slug",
        "description",
        "category__name",
    )

    prepopulated_fields = {
        "slug": ("name",),
    }

    readonly_fields = (
        "slug",
        "created_at",
    )

    ordering = ("name",)


class ProductImageInline(admin.TabularInline):

    model = ProductImage
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    list_display = (
        "title",
        "category",
        "price",
        "status",
        "created_at",
    )

    list_filter = (
        "category",
        "status",
        "created_at",
    )

    search_fields = (
        "title",
        "description",
        "category__name",
    )

    autocomplete_fields = (
        "category",
    )

    list_select_related = (
        "category",
    )

    readonly_fields = (
        "created_at",
    )

    inlines = [
        ProductImageInline,
    ]

    ordering = (
        "-created_at",
        "-id",
    )