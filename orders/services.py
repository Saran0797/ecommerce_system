from collections import defaultdict
from decimal import Decimal
from common.choices import OrderStatus
from django.db import IntegrityError, transaction
from rest_framework.exceptions import ValidationError
from orders.models import Order, OrderItem
from products.models import Product
from django.core.cache import cache


def create_order(*, customer_name, customer_email, items, idempotency_key):
    if not idempotency_key:
        raise ValidationError({
            "idempotency_key": "Idempotency-Key header is required."
        })

    existing_order = (
        Order.objects
        .filter(idempotency_key=idempotency_key)
        .prefetch_related("items__product", "payment_attempts")
        .first()
    )

    if existing_order:
        return existing_order, False

    product_quantity_map = defaultdict(int)

    for item in items:
        product_id = item["product_id"]
        quantity = item["quantity"]
        product_quantity_map[product_id] += quantity

    product_ids = list(product_quantity_map.keys())

    try:
        with transaction.atomic():
            duplicate_order = (
                Order.objects
                .select_for_update()
                .filter(idempotency_key=idempotency_key)
                .prefetch_related("items__product", "payment_attempts")
                .first()
            )

            if duplicate_order:
                return duplicate_order, False

            products = (
                Product.objects
                .select_for_update()
                .filter(id__in=product_ids, is_active=True)
            )

            products_by_id = {product.id: product for product in products}

            missing_product_ids = set(product_ids) - set(products_by_id.keys())

            if missing_product_ids:
                raise ValidationError({
                    "items": f"Invalid or inactive product IDs: {list(missing_product_ids)}"
                })

            total_amount = Decimal("0.00")

            for product_id, quantity in product_quantity_map.items():
                product = products_by_id[product_id]

                if product.available_stock < quantity:
                    raise ValidationError({
                        "items": (
                            f"Insufficient stock for product {product.name}. "
                            f"Available stock: {product.available_stock}, "
                            f"requested quantity: {quantity}."
                        )
                    })

                total_amount += product.price * quantity

            order = Order.objects.create(
                customer_name=customer_name,
                customer_email=customer_email,
                total_amount=total_amount,
                status=OrderStatus.PENDING_PAYMENT,
                idempotency_key=idempotency_key,
            )

            order_items = []

            for product_id, quantity in product_quantity_map.items():
                product = products_by_id[product_id]
                line_total = product.price * quantity

                product.available_stock -= quantity
                product.save(update_fields=["available_stock", "updated_at"])

                order_items.append(
                    OrderItem(
                        order=order,
                        product=product,
                        quantity=quantity,
                        unit_price=product.price,
                        line_total=line_total,
                    )
                )

            OrderItem.objects.bulk_create(order_items)

            transaction.on_commit(lambda: cache.delete("product_list"))

    except IntegrityError:
        existing_order = (
            Order.objects
            .filter(idempotency_key=idempotency_key)
            .prefetch_related("items__product", "payment_attempts")
            .first()
        )

        if existing_order:
            return existing_order, False

        raise

    order = (
        Order.objects
        .prefetch_related("items__product", "payment_attempts")
        .get(id=order.id)
    )

    return order, True
