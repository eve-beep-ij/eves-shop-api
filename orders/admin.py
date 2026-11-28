
from django.contrib import admin

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "product_name", "price", "supplier_cost", "quantity")
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "full_name",
        "phone",
        "city",
        "total",
        "payment_status",
        "status",
        "created_at",
    )
    list_editable = ("status",)
    list_filter = ("payment_status", "status", "created_at")
    search_fields = ("full_name", "phone", "tracking_number", "payment_reference")
    readonly_fields = (
        "user",
        "total",
        "payment_status",
        "payment_reference",
        "paid_at",
        "created_at",
    )
    inlines = [OrderItemInline]