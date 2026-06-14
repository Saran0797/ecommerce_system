from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from payments.serializers import PaymentAttemptSerializer, PaymentInitiateSerializer
from payments.services import initiate_payment


class PaymentInitiateAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PaymentInitiateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        payment_attempt = initiate_payment(
            order_id=serializer.validated_data["order_id"],
            simulation_type=serializer.validated_data["simulation_type"],
            payment_method=serializer.validated_data.get("payment_method", "CARD"),
        )

        response_serializer = PaymentAttemptSerializer(payment_attempt)

        return Response(
            {
                "message": "Payment processing started.",
                "payment": response_serializer.data,
            },
            status=status.HTTP_202_ACCEPTED,
        )