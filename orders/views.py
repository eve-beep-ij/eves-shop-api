
import hashlib
import hmac
import json
import uuid

import requests
from django.conf import settings
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Order
from .serializers import OrderSerializer, PlaceOrderSerializer

PAYSTACK_URL = "https://api.paystack.co"


def paystack_headers():
    return {
        "Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}",
        "Content-Type": "application/json",
    }


def confirm_with_paystack(order, reference):
    """Ask Paystack whether this payment really succeeded.

    Returns "paid", "failed", "pending" or "error".
    """
    try:
        response = requests.get(
            f"{PAYSTACK_URL}/transaction/verify/{reference}",
            headers=paystack_headers(),
            timeout=15,
        )
        body = response.json()
    except (requests.RequestException, ValueError):
        return "error"

    data = body.get("data") or {}

    # Only mark as paid if Paystack says success AND the amount is right.
    if (
        body.get("status")
        and data.get("status") == "success"
        and data.get("amount") == int(order.total * 100)
        and data.get("currency") == "NGN"
    ):
        order.payment_status = "paid"
        order.paid_at = timezone.now()
        order.save(update_fields=["payment_status", "paid_at"])
        return "paid"

    if data.get("status") == "failed":
        order.payment_status = "failed"
        order.save(update_fields=["payment_status"])
        return "failed"

    return "pending"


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


class StartPayment(APIView):
    """POST: ask Paystack for a payment page for one of my orders."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            order = Order.objects.get(pk=pk, user=request.user)
        except Order.DoesNotExist:
            return Response({"detail": "Order not found."}, status=status.HTTP_404_NOT_FOUND)

        if order.payment_status == "paid":
            return Response(
                {"detail": "This order is already paid."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not request.user.email:
            return Response(
                {"detail": "Your account needs an email address to pay."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # A new reference for every payment attempt.
        reference = f"order{order.pk}-{uuid.uuid4().hex[:12]}"

        payload = {
            "email": request.user.email,
            "amount": int(order.total * 100),  # Paystack counts in kobo
            "currency": "NGN",
            "reference": reference,
            "callback_url": f"{settings.FRONTEND_URL}/payment/callback",
        }

        try:
            response = requests.post(
                f"{PAYSTACK_URL}/transaction/initialize",
                json=payload,
                headers=paystack_headers(),
                timeout=15,
            )
            body = response.json()
        except (requests.RequestException, ValueError):
            return Response(
                {"detail": "Could not reach Paystack. Please try again."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        if not body.get("status"):
            return Response(
                {"detail": "Paystack could not start the payment."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        order.payment_reference = reference
        order.payment_status = "unpaid"
        order.save(update_fields=["payment_reference", "payment_status"])

        return Response(
            {
                "authorization_url": body["data"]["authorization_url"],
                "reference": reference,
            }
        )


class VerifyPayment(APIView):
    """POST: after the customer returns, confirm with Paystack that they paid."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        reference = request.data.get("reference", "")

        try:
            order = Order.objects.get(payment_reference=reference, user=request.user)
        except Order.DoesNotExist:
            return Response({"detail": "Order not found."}, status=status.HTTP_404_NOT_FOUND)

        # Already confirmed earlier (for example by the webhook), nothing more to do.
        if order.payment_status == "paid":
            return Response(OrderSerializer(order).data)

        result = confirm_with_paystack(order, reference)

        if result == "paid":
            return Response(OrderSerializer(order).data)

        if result == "error":
            return Response(
                {"detail": "Could not reach Paystack. Please try again."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(
            {"detail": "We could not confirm this payment."},
            status=status.HTTP_400_BAD_REQUEST,
        )


class PaystackWebhook(APIView):
    """POST: Paystack tells us directly when a payment succeeded."""

    # Paystack is not a logged-in customer, so no login is needed.
    # The signature check below is what proves the call is real.
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        # Read the raw body first. The signature is made from these exact bytes.
        raw_body = request.body
        signature = request.headers.get("x-paystack-signature", "")

        if not settings.PAYSTACK_SECRET_KEY:
            return Response(status=status.HTTP_401_UNAUTHORIZED)

        expected = hmac.new(
            settings.PAYSTACK_SECRET_KEY.encode(), raw_body, hashlib.sha512
        ).hexdigest()

        if not hmac.compare_digest(expected, signature):
            return Response(status=status.HTTP_401_UNAUTHORIZED)

        try:
            payload = json.loads(raw_body)
        except ValueError:
            return Response(status=status.HTTP_400_BAD_REQUEST)

        if payload.get("event") == "charge.success":
            data = payload.get("data") or {}
            reference = data.get("reference", "")
            order = Order.objects.filter(payment_reference=reference).first()

            # Skip orders we don't know, or that are already marked paid.
            if order and order.payment_status != "paid":
                confirm_with_paystack(order, reference)

        # Always answer 200 so Paystack knows we received it.
        return Response(status=status.HTTP_200_OK)