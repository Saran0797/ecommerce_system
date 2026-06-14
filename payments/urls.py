from django.urls import path

from payments.views import PaymentInitiateAPIView

urlpatterns = [
    path("initiate/", PaymentInitiateAPIView.as_view(), name="payment-initiate"),
]