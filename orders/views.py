from rest_framework import generics, permissions, status
from rest_framework.response import Response

from .models import Order
from .serializers import OrderSerializer, PlaceOrderSerializer


class OrderListCreate(generics.ListCreateAPIView):
    """GET: my orders. POST: place a new order."""

    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).prefetch_related("items")

    def get_serializer_class(self):
        if self.request.method == "POST":
            return PlaceOrderSerializer
        return OrderSerializer

    def create(self, request, *args, **kwargs):
        serializer = PlaceOrderSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class OrderDetail(generics.RetrieveAPIView):
    """GET: one of my orders."""

    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # A customer can only open their own orders.
        return Order.objects.filter(user=self.request.user).prefetch_related("items")