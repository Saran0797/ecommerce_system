from django.urls import path

from products.views import ProductListCreateAPIView

urlpatterns = [
    path("", ProductListCreateAPIView.as_view(), name="product-list-create"),
]