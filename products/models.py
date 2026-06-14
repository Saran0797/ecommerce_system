from django.core.exceptions import ValidationError
from django.db import models

from common.models import TimeStampedModel


class Product(TimeStampedModel):
    name = models.CharField(max_length=255)
    sku = models.CharField(max_length=100, unique=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    available_stock = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def clean(self):
        if self.price is not None and self.price <= 0:
            raise ValidationError({
                "price": "Price must be greater than zero."
            })

        if self.available_stock is not None and self.available_stock < 0:
            raise ValidationError({
                "available_stock": "Available stock cannot be negative."
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        self.sku = self.sku.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} - {self.sku}"
