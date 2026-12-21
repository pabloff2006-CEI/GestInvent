import uuid
from decimal import Decimal
from django.db import models




class Provider(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    code_factusol = models.CharField(
        max_length=50,
        unique=True,
        null=True,
        blank=True
    )
    name = models.CharField(max_length=150)

    def __str__(self):
        return self.name


class Location(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    code = models.CharField(
        max_length=50,
        unique=True
    )
    description = models.CharField(
        max_length=255,
        unique=True
    )
    meta = models.JSONField(
        null=True,
        blank=True  
    )

    def __str__(self):
        return self.description


class Product(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    code = models.CharField(
        max_length=100,
        unique=True
    )
    reference_provider = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )
    description = models.CharField(max_length=255)
    cost_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00")
    )
    sale_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )
    margin_over_cost = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        null=True,
        blank=True
    )
    profitability = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        null=True,
        blank=True
    )
    provider = models.ForeignKey(
        "web.Provider",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="products"
    )

    def __str__(self):
        return f"{self.code} - {self.description}"


class Stock(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="stock_entries"
    )
    location = models.ForeignKey(
        "web.Location",
        on_delete=models.PROTECT,
        related_name="stock_entries"
    )
    quantity = models.PositiveIntegerField(default=0)
    minimum_quantity = models.PositiveIntegerField(default=0)
    date_last_count = models.DateField(
        null=True,
        blank=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["product", "location"],
                name="unique_product_location_stock"
            )
        ]

    def __str__(self):
        return f"{self.product} - {self.location}: {self.quantity}"