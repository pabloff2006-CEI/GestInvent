
"""Modelos que representan los datos y las relaciones del inventario."""

import uuid
from decimal import Decimal
from django.db import models
from django.core.exceptions import ValidationError
from django.conf import settings
from django.core.validators import MinValueValidator


class Provider(models.Model):
    """Representa un proveedor de productos."""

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
        """Devuelve el nombre del proveedor."""
        return self.name


class Location(models.Model):
    """Representa una localización dentro de la estructura del almacén."""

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

    parent = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="children",
    )

    def __str__(self):
        """Devuelve la descripción de la localización."""
        return self.description

    def clean(self):
        """Valida la jerarquía y las dependencias de la localización."""
        super().clean()

        if not self.parent_id:
            return

        if self.pk and self.parent_id == self.pk:
            raise ValidationError({
                "parent": "Una localización no puede ser su propia ubicación padre."
            })

        ancestor = self.parent

        while ancestor:
            if self.pk and ancestor.pk == self.pk:
                raise ValidationError({
                    "parent": "No puedes seleccionar una localización descendiente como padre."
                })

            ancestor = ancestor.parent

        if self.parent.stock_entries.exists():
            raise ValidationError({
                "parent": "No puedes crear subsecciones dentro de una localización que tiene existencias."
            })


class Product(models.Model):
    """Representa un producto del inventario."""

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
        """Devuelve el código y la descripción del producto."""
        return f"{self.code} - {self.description}"


class Stock(models.Model):
    """Representa las existencias de un producto en una localización."""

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
        """Define las restricciones del modelo de existencias."""

        constraints = [
            models.UniqueConstraint(
                fields=["product", "location"],
                name="unique_product_location_stock"
            )
        ]

    def __str__(self):
        """Devuelve el producto, la localización y su cantidad."""
        return f"{self.product} - {self.location}: {self.quantity}"

    def clean(self):
        """Valida que las existencias pertenezcan a una localización final."""
        super().clean()

        if self.location_id and self.location.children.exists():
            raise ValidationError({
                "location": "No puedes asignar existencias a una localización que contiene subsecciones."
            })


## Entidades para comenzar la gestion del almacen

class Movement(models.Model):
    """Representa la cabecera de un movimiento de inventario."""

    class Type(models.TextChoices):
        """Define los tipos de movimiento de inventario."""

        ENTRY = "ENTRY", "Entrada"
        EXIT = "EXIT", "Salida"
        TRANSFER = "TRANSFER", "Traslado"
        ADJUSTMENT = "ADJUSTMENT", "Ajuste"

    class Source(models.TextChoices):
        """Define el origen de un movimiento de inventario."""

        MANUAL = "MANUAL", "Movimiento manual"
        INSTALLER_PICKUP = "INSTALLER_PICKUP", "Recogida de instalador"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    movement_type = models.CharField(
        max_length=12,
        choices=Type.choices
    )

    source = models.CharField(
        max_length=20,
        choices=Source.choices,
        default=Source.MANUAL
    )

    created_at = models.DateTimeField(auto_now_add=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="inventory_movements"
    )

    notes = models.TextField(
        blank=True
    )

    class Meta:
        """Define el orden de consulta de los movimientos."""

        ordering = ["-created_at"]

    def __str__(self):
        """Devuelve el tipo y la fecha del movimiento."""
        return f"{self.get_movement_type_display()} - {self.created_at}"


class MovementLine(models.Model):
    """Representa un producto y su cantidad dentro de un movimiento."""

    class AdjustmentDirection(models.TextChoices):
        """Define las direcciones posibles de un ajuste de existencias."""

        INCREASE = "INCREASE", "Aumento"
        DECREASE = "DECREASE", "Disminución"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    movement = models.ForeignKey(
        Movement,
        on_delete=models.PROTECT,
        related_name="lines"
    )

    product = models.ForeignKey(
        "web.Product",
        on_delete=models.PROTECT,
        related_name="movement_lines"
    )

    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    origin = models.ForeignKey(
        "web.Location",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movement_origins"
    )

    destination = models.ForeignKey(
        "web.Location",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movement_destinations"
    )

    location = models.ForeignKey(
        "web.Location",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movement_adjustments"
    )

    adjustment_direction = models.CharField(
        max_length=10,
        choices=AdjustmentDirection.choices,
        blank=True
    )

    class Meta:
        """Define el orden y las restricciones de las líneas de movimiento."""

        ordering = ["product__code"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name="movement_line_quantity_positive"
            )
        ]

    def __str__(self):
        """Devuelve el producto y la cantidad de la línea."""
        return f"{self.product} - {self.quantity}"

    def clean(self):
        """Valida las localizaciones y los datos según el tipo de movimiento."""
        super().clean()

        try:
            movement = self.movement
        except MovementLine.movement.RelatedObjectDoesNotExist:
            return

        movement_type = movement.movement_type
        errors = {}

        if movement_type == Movement.Type.ENTRY:
            if not self.destination_id:
                errors["destination"] = "Debes seleccionar la localización de destino."

            if self.origin_id:
                errors["origin"] = "Una entrada no puede tener localización de origen."

            if self.location_id:
                errors["location"] = "Una entrada no utiliza una localización de ajuste."

            if self.adjustment_direction:
                errors["adjustment_direction"] = "Una entrada no utiliza dirección de ajuste."

        elif movement_type == Movement.Type.EXIT:
            if not self.origin_id:
                errors["origin"] = "Debes seleccionar la localización de origen."

            if self.destination_id:
                errors["destination"] = "Una salida no puede tener localización de destino."

            if self.location_id:
                errors["location"] = "Una salida no utiliza una localización de ajuste."

            if self.adjustment_direction:
                errors["adjustment_direction"] = "Una salida no utiliza dirección de ajuste."

        elif movement_type == Movement.Type.TRANSFER:
            if not self.origin_id:
                errors["origin"] = "Debes seleccionar la localización de origen."

            if not self.destination_id:
                errors["destination"] = "Debes seleccionar la localización de destino."

            if self.origin_id and self.origin_id == self.destination_id:
                errors["destination"] = "El origen y el destino deben ser distintos."

            if self.location_id:
                errors["location"] = "Un traslado no utiliza una localización de ajuste."

            if self.adjustment_direction:
                errors["adjustment_direction"] = "Un traslado no utiliza dirección de ajuste."

        elif movement_type == Movement.Type.ADJUSTMENT:
            if not self.location_id:
                errors["location"] = "Debes seleccionar la localización que vas a ajustar."

            if self.origin_id:
                errors["origin"] = "Un ajuste no utiliza localización de origen."

            if self.destination_id:
                errors["destination"] = "Un ajuste no utiliza localización de destino."

            if not self.adjustment_direction:
                errors["adjustment_direction"] = "Debes indicar si el ajuste aumenta o disminuye las existencias."

        if errors:
            raise ValidationError(errors)

        location_ids = [
            self.origin_id,
            self.destination_id,
            self.location_id,
        ]

        for location_id in filter(None, location_ids):
            if Location.objects.filter(
                pk=location_id,
                children__isnull=False
            ).exists():
                raise ValidationError(
                    "Los movimientos solo pueden utilizar localizaciones sin subsecciones."
                )