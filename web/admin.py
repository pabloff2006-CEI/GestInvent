
from django.contrib import admin

from .models import (
    Location,
    Provider,
    Product,
    Stock,
    Movement,
    MovementLine,
)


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

    list_filter = ("provider",)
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
        "parent",
    )

    search_fields = (
        "code",
        "description",
        "parent__code",
        "parent__description",
    )

    ordering = ("code",)
    list_per_page = 25
    list_select_related = ("parent",)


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

    readonly_fields = (
        "quantity",
        "date_last_count",
    )

    ordering = ("product__code",)
    list_per_page = 25
    list_select_related = ("product", "location")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class MovementLineInline(admin.TabularInline):
    model = MovementLine
    extra = 0
    can_delete = False
    show_change_link = False

    fields = (
        "product",
        "quantity",
        "origin",
        "destination",
        "location",
        "adjustment_direction",
    )

    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Movement)
class MovementAdmin(admin.ModelAdmin):
    list_display = (
        "movement_type",
        "created_at",
        "created_by",
    )

    search_fields = (
        "notes",
        "created_by__username",
    )

    list_filter = (
        "movement_type",
        "created_at",
    )

    ordering = ("-created_at",)
    list_per_page = 25
    list_select_related = ("created_by",)

    readonly_fields = (
        "movement_type",
        "created_at",
        "created_by",
        "notes",
    )

    inlines = (MovementLineInline,)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
