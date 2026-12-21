from django.contrib import admin
from .models import Location, Provider, Product, Stock


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "description",
        "provider",
        "reference_provider",
        "cost_price",
        "margin_over_cost",
        "sale_price",
        "profitability",
    )

    search_fields = (
        "code",
        "description",
        "reference_provider",
        "provider__name",
    )

    list_filter = (
        "provider",
    )

    ordering = ("code",)
    list_per_page = 25
    list_select_related = ("provider",)


@admin.register(Provider)
class ProviderAdmin(admin.ModelAdmin):
    list_display = (
        "code_factusol",
        "name",
    )

    search_fields = (
        "code_factusol",
        "name",
    )

    ordering = ("name",)
    list_per_page = 25


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "description",
    )

    search_fields = (
        "code",
        "description",
    )

    ordering = ("code",)
    list_per_page = 25


@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = (
        "product",
        "location",
        "quantity",
        "minimum_quantity",
        "date_last_count",
    )

    search_fields = (
        "product__code",
        "product__description",
        "location__code",
        "location__description",
    )

    list_filter = (
        "location",
        "date_last_count",
    )

    ordering = ("product__code",)
    list_per_page = 25
    list_select_related = ("product", "location")