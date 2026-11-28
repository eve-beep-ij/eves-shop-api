
from django.urls import path

from . import views

urlpatterns = [
    path("", views.OrderListCreate.as_view()),
    path("<int:pk>/", views.OrderDetail.as_view()),
    path("<int:pk>/pay/", views.StartPayment.as_view()),
    path("verify/", views.VerifyPayment.as_view()),
    path("paystack-webhook/", views.PaystackWebhook.as_view()),
]