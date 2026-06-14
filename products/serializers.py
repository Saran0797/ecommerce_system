from rest_framework import serializers

from products.models import Product


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "sku",
            "price",
            "available_stock",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than zero.")
        return value

    def validate_available_stock(self, value):
        if value < 0:
            raise serializers.ValidationError("Available stock cannot be negative.")
        return value

    def validate_sku(self, value):
        sku = value.strip().upper()

        existing_product = Product.objects.filter(sku=sku)

        if self.instance:
            existing_product = existing_product.exclude(id=self.instance.id)

        if existing_product.exists():
            raise serializers.ValidationError("Product with this SKU already exists.")

        return sku
