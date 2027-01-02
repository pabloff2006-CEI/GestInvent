
"""Genera archivos CSV con los datos del inventario y sus movimientos."""

import csv

from django.http import HttpResponse
from django.utils import timezone

from .models import (
    Product,
    Provider,
    Location,
    Stock,
    Movement,
)


def create_csv_response(filename, headers):
    """Crea una respuesta CSV preparada para su descarga."""

    response = HttpResponse(
        content_type="text/csv; charset=utf-8"
    )

    response["Content-Disposition"] = (
        f'attachment; filename="{filename}"'
    )

    # BOM para facilitar la lectura de caracteres españoles en Excel.
    response.write("\ufeff")

    writer = csv.writer(
        response,
        delimiter=";",
        quoting=csv.QUOTE_MINIMAL,
    )

    writer.writerow(headers)

    return response, writer


def safe_csv_row(writer, values):
    """Protege los valores de texto frente a la inyección de fórmulas CSV."""

    safe_values = []

    for value in values:
        if isinstance(value, str):
            if value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")):
                value = "'" + value

        safe_values.append(value)

    writer.writerow(safe_values)


def decimal_csv(value):
    """Convierte un valor decimal al formato utilizado en los archivos CSV."""

    if value is None:
        return ""

    return format(value, ".2f").replace(".", ",")


def export_products_csv():
    """Exporta los productos y sus datos económicos a un archivo CSV."""

    response, writer = create_csv_response(
        "productos.csv",
        [
            "Código",
            "Referencia del proveedor",
            "Descripción",
            "Proveedor",
            "Precio de coste",
            "Margen sobre coste (%)",
            "Precio de venta",
            "Rentabilidad (%)",
        ],
    )

    products = (
        Product.objects
        .select_related("provider")
        .order_by("code")
    )

    for product in products:
        safe_csv_row(writer, [
            product.code,
            product.reference_provider or "",
            product.description,
            product.provider.name if product.provider else "",
            decimal_csv(product.cost_price),
            decimal_csv(product.margin_over_cost),
            decimal_csv(product.sale_price),
            decimal_csv(product.profitability),
        ])

    return response


def export_providers_csv():
    """Exporta los proveedores y sus datos identificativos a un archivo CSV."""

    response, writer = create_csv_response(
        "proveedores.csv",
        [
            "Código Factusol",
            "Nombre",
        ],
    )

    providers = Provider.objects.order_by("name")

    for provider in providers:
        safe_csv_row(writer, [
            provider.code_factusol or "",
            provider.name,
        ])

    return response


def export_locations_csv():
    """Exporta las localizaciones y sus relaciones jerárquicas a un archivo CSV."""

    response, writer = create_csv_response(
        "localizaciones.csv",
        [
            "Código",
            "Descripción",
            "Código de localización padre",
            "Descripción de localización padre",
        ],
    )

    locations = (
        Location.objects
        .select_related("parent")
        .order_by("code")
    )

    for location in locations:
        safe_csv_row(writer, [
            location.code,
            location.description,
            location.parent.code if location.parent else "",
            location.parent.description if location.parent else "",
        ])

    return response


def export_stock_csv():
    """Exporta las existencias y sus datos asociados a un archivo CSV."""

    response, writer = create_csv_response(
        "stock.csv",
        [
            "Código de producto",
            "Descripción del producto",
            "Código de localización",
            "Descripción de localización",
            "Cantidad",
            "Stock mínimo",
            "Fecha del último recuento",
        ],
    )

    stocks = (
        Stock.objects
        .select_related("product", "location")
        .order_by("product__code", "location__code")
    )

    for stock in stocks:
        safe_csv_row(writer, [
            stock.product.code,
            stock.product.description,
            stock.location.code,
            stock.location.description,
            stock.quantity,
            stock.minimum_quantity,
            (
                stock.date_last_count.strftime("%d/%m/%Y")
                if stock.date_last_count else ""
            ),
        ])

    return response


def export_movements_csv():
    """Exporta los movimientos y sus líneas de producto a un archivo CSV."""

    response, writer = create_csv_response(
        "movimientos.csv",
        [
            "Identificador del movimiento",
            "Tipo de movimiento",
            "Fecha",
            "Usuario",
            "Observaciones",
            "Código de producto",
            "Descripción del producto",
            "Cantidad",
            "Localización de origen",
            "Localización de destino",
            "Localización del ajuste",
            "Dirección del ajuste",
        ],
    )

    movements = (
        Movement.objects
        .select_related("created_by")
        .prefetch_related(
            "lines__product",
            "lines__origin",
            "lines__destination",
            "lines__location",
        )
        .order_by("-created_at")
    )

    for movement in movements:
        movement_date = timezone.localtime(
            movement.created_at
        ).strftime("%d/%m/%Y %H:%M:%S")

        lines = movement.lines.all()

        # Cada línea ocupa una fila.
        # Los datos generales del movimiento se repiten
        # para que cada fila pueda entenderse por separado.

        if not lines.exists():
            safe_csv_row(writer, [
                str(movement.pk),
                movement.get_movement_type_display(),
                movement_date,
                movement.created_by.username,
                movement.notes,
                "",
                "",
                "",
                "",
                "",
                "",
                "",
            ])

            continue

        for line in lines:
            safe_csv_row(writer, [
                str(movement.pk),
                movement.get_movement_type_display(),
                movement_date,
                movement.created_by.username,
                movement.notes,
                line.product.code,
                line.product.description,
                line.quantity,
                line.origin.code if line.origin else "",
                line.destination.code if line.destination else "",
                line.location.code if line.location else "",
                line.get_adjustment_direction_display(),
            ])

    return response
