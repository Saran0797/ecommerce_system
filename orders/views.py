from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from orders.models import Order
from orders.serializers import OrderCreateSerializer, OrderReadSerializer, OrderStatusSerializer
from orders.services import create_order


class OrderCreateAPIView(generics.CreateAPIView):
    serializer_class = OrderCreateSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        idempotency_key = request.headers.get("Idempotency-Key")

        order, created = create_order(
            customer_name=serializer.validated_data["customer_name"],
            customer_email=serializer.validated_data["customer_email"],
            items=serializer.validated_data["items"],
            idempotency_key=idempotency_key,
        )

        response_serializer = OrderReadSerializer(order)

        response_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK

        return Response(response_serializer.data, status=response_status)


class OrderDetailAPIView(generics.RetrieveAPIView):
    queryset = Order.objects.prefetch_related("items__product", "payment_attempts", )
    serializer_class = OrderReadSerializer
    permission_classes = [AllowAny]


class OrderStatusAPIView(generics.RetrieveAPIView):
    queryset = Order.objects.prefetch_related("payment_attempts")
    serializer_class = OrderStatusSerializer
    permission_classes = [AllowAny]
