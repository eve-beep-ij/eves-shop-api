from django.contrib import admin

from .models import Category, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "selling_price",
        "supplier_cost",
        "profit",
        "supplier_name",
        "is_available",
    )
    list_filter = ("category", "is_available")
    search_fields = ("name", "supplier_name")