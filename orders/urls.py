from django.urls import path

from orders.views import OrderCreateAPIView, OrderDetailAPIView, OrderStatusAPIView

urlpatterns = [
    path("", OrderCreateAPIView.as_view(), name="order-create"),
    path("<int:pk>/", OrderDetailAPIView.as_view(), name="order-detail"),
    path("<int:pk>/status/", OrderStatusAPIView.as_view(), name="order-status"),
]