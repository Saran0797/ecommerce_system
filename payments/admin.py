from django.contrib import admin

from payments.models import PaymentAttempt


@admin.register(PaymentAttempt)
class PaymentAttemptAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "order",
        "amount",
        "status",
        "simulation_type",
        "payment_method",
        "created_at",
    ]
    list_filter = ["status", "simulation_type", "payment_method", "created_at"]
    search_fields = ["order__order_number", "order__customer_email"]
    readonly_fields = [
        "order",
        "amount",
        "status",
        "simulation_type",
        "payment_method",
        "failure_reason",
        "created_at",
        "updated_at",
    ]