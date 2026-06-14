from django.core.cache import cache
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from products.models import Product
from products.serializers import ProductSerializer


PRODUCT_LIST_CACHE_KEY = "product_list"


class ProductListCreateAPIView(generics.ListCreateAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]

    def list(self, request, *args, **kwargs):
        cached_products = cache.get(PRODUCT_LIST_CACHE_KEY)

        if cached_products is not None:
            return Response({
                "source": "cache",
                "results": cached_products,
            })

        products = self.get_queryset()
        serializer = self.get_serializer(products, many=True)

        cache.set(PRODUCT_LIST_CACHE_KEY, serializer.data, timeout=60)

        return Response({
            "source": "database",
            "results": serializer.data,
        })

    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)

        if response.status_code == status.HTTP_201_CREATED:
            cache.delete(PRODUCT_LIST_CACHE_KEY)

        return response