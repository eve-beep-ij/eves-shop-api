
from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from products.models import Product

from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    """How an item inside an order is shown back to the customer."""

    line_total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = ["id", "product", "product_name", "price", "quantity", "line_total"]


class OrderSerializer(serializers.ModelSerializer):
    """How an order is shown back to the customer (no supplier details)."""

    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "full_name",
            "phone",
            "address",
            "city",
            "state",
            "status",
            "payment_status",
            "tracking_number",
            "total",
            "created_at",
            "items",
        ]
        read_only_fields = fields


class CartItemSerializer(serializers.Serializer):
    """One line of the cart that React sends: a product id and a quantity."""

    product = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.filter(is_available=True)
    )
    quantity = serializers.IntegerField(min_value=1, max_value=20)


class PlaceOrderSerializer(serializers.ModelSerializer):
    """Reads the delivery details and cart, then builds the order."""

    items = CartItemSerializer(many=True, write_only=True)

    class Meta:
        model = Order
        fields = ["full_name", "phone", "address", "city", "state", "items"]

    def validate_items(self, items):
        if not items:
            raise serializers.ValidationError("Your cart is empty.")
        return items

    @transaction.atomic
    def create(self, validated_data):
        items = validated_data.pop("items")
        user = self.context["request"].user
        order = Order.objects.create(user=user, **validated_data)

        total = Decimal("0")
        for item in items:
            product = item["product"]
            quantity = item["quantity"]
            OrderItem.objects.create(
                order=order,
                product=product,
                product_name=product.name,
                price=product.selling_price,
                supplier_cost=product.supplier_cost,
                quantity=quantity,
            )
            total += product.selling_price * quantity

        order.total = total
        order.save()
        return order