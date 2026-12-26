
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
    """
    Evita que los textos introducidos por usuarios
    puedan interpretarse como fórmulas al abrir el CSV.
    """

    safe_values = []

    for value in values:
        if isinstance(value, str):
            if value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")):
                value = "'" + value

        safe_values.append(value)

    writer.writerow(safe_values)


def decimal_csv(value):
    if value is None:
        return ""

    return format(value, ".2f").replace(".", ",")


def export_products_csv():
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


