
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models.deletion import ProtectedError
from django.views.decorators.http import require_http_methods
from django.db.models import Count, F, Prefetch, Sum

from .forms import (
    ProductForm,
    ProductDeleteForm,
    ProviderForm,
    ProviderDeleteForm,
    LocationForm,
    LocationDeleteForm,
    StockForm,
    StockDeleteForm,
    MovementForm,
    MovementLineFormSet,
)

from .models import (
    Product,
    Provider,
    Location,
    Stock,
    Movement,
)

from .services import register_movement

from .exports import (
    export_products_csv,
    export_providers_csv,
    export_locations_csv,
    export_stock_csv,
    export_movements_csv,
)


def landing(request):
    return render(request, "landing/landing.html")


@login_required(login_url="login")
@permission_required("web.view_stock", raise_exception=True)
def dashboard(request):

    total_units = (
        Stock.objects.aggregate(total=Sum("quantity"))["total"] or 0
    )

    product_count = (
        Stock.objects
        .filter(quantity__gt=0)
        .values("product_id")
        .distinct()
        .count()
    )

    location_count = (
        Stock.objects
        .filter(quantity__gt=0)
        .values("location_id")
        .distinct()
        .count()
    )

    low_stock_queryset = Stock.objects.filter(
        minimum_quantity__gt=0,
        quantity__lte=F("minimum_quantity"),
    )

    low_stock = (
        low_stock_queryset
        .select_related("product", "location")
        .order_by("quantity", "product__code")[:5]
    )

    low_stock_count = low_stock_queryset.count()

    recent_movements = (
        Movement.objects
        .select_related("created_by")
        .prefetch_related("lines")
        [:8]
    )

    context = {
        "total_units": total_units,
        "product_count": product_count,
        "location_count": location_count,
        "low_stock": low_stock,
        "low_stock_count": low_stock_count,
        "recent_movements": recent_movements,
    }

    return render(
        request,
        "management/dashboard/dashboard.html",
        context,
    )


@login_required(login_url="login")
@permission_required("web.view_product", raise_exception=True)
def product_list(request):
    products = Product.objects.select_related("provider").order_by("code")

    return render(
        request,
        "management/products/product_list.html",
        {"products": products}
    )


@login_required(login_url="login")
@permission_required("web.add_product", raise_exception=True)
def product_create(request):
    form = ProductForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "El producto se ha creado correctamente.")
        return redirect("product_list")

    return render(
        request,
        "management/products/product_form.html",
        {
            "form": form,
            "is_create": True,
        }
    )


@login_required(login_url="login")
@permission_required("web.change_product", raise_exception=True)
def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, instance=product)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Los cambios se han guardado correctamente.")
        return redirect("product_list")

    return render(
        request,
        "management/products/product_form.html",
        {
            "form": form,
            "is_create": False,
        }
    )


@login_required(login_url="login")
@permission_required("web.delete_product", raise_exception=True)
@require_http_methods(["GET", "POST"])
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)

    form = ProductDeleteForm(
        request.POST if request.method == "POST" else None,
        product=product,
    )

    if request.method == "POST" and form.is_valid():
        try:
            product.delete()
        except ProtectedError:
            messages.error(
                request,
                "No se puede eliminar este producto porque tiene registros de stock asociados."
            )
        else:
            messages.success(
                request,
                "El producto se ha eliminado correctamente."
            )
            return redirect("product_list")

    return render(
        request,
        "management/products/product_confirm_delete.html",
        {
            "product": product,
            "form": form,
        }
    )


@login_required(login_url="login")
@permission_required("web.view_provider", raise_exception=True)
def provider_list(request):
    providers = Provider.objects.order_by("name")

    return render(
        request,
        "management/providers/provider_list.html",
        {"providers": providers}
    )


@login_required(login_url="login")
@permission_required("web.add_provider", raise_exception=True)
def provider_create(request):
    form = ProviderForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "El proveedor se ha creado correctamente.")
        return redirect("provider_list")

    return render(
        request,
        "management/providers/provider_form.html",
        {
            "form": form,
            "is_create": True,
        }
    )


@login_required(login_url="login")
@permission_required("web.change_provider", raise_exception=True)
def provider_update(request, pk):
    provider = get_object_or_404(Provider, pk=pk)
    form = ProviderForm(request.POST or None, instance=provider)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Los cambios se han guardado correctamente.")
        return redirect("provider_list")

    return render(
        request,
        "management/providers/provider_form.html",
        {
            "form": form,
            "is_create": False,
        }
    )


@login_required(login_url="login")
@permission_required("web.delete_provider", raise_exception=True)
@require_http_methods(["GET", "POST"])
def provider_delete(request, pk):
    provider = get_object_or_404(Provider, pk=pk)

    form = ProviderDeleteForm(
        request.POST if request.method == "POST" else None,
        provider=provider,
    )

    if request.method == "POST" and form.is_valid():
        try:
            provider.delete()
        except ProtectedError:
            messages.error(
                request,
                "No se puede eliminar este proveedor porque tiene productos asociados."
            )
        else:
            messages.success(
                request,
                "El proveedor se ha eliminado correctamente."
            )
            return redirect("provider_list")

    return render(
        request,
        "management/providers/provider_confirm_delete.html",
        {
            "provider": provider,
            "form": form,
        }
    )


@login_required(login_url="login")
@permission_required("web.view_location", raise_exception=True)
def location_list(request):
    locations = Location.objects.select_related("parent").order_by("code")

    return render(
        request,
        "management/locations/location_list.html",
        {"locations": locations}
    )


@login_required(login_url="login")
@permission_required("web.add_location", raise_exception=True)
def location_create(request):
    form = LocationForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "La localización se ha creado correctamente.")
        return redirect("location_list")

    return render(
        request,
        "management/locations/location_form.html",
        {"form": form, "is_create": True}
    )


@login_required(login_url="login")
@permission_required("web.change_location", raise_exception=True)
def location_update(request, pk):
    location = get_object_or_404(Location, pk=pk)
    form = LocationForm(request.POST or None, instance=location)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Los cambios se han guardado correctamente.")
        return redirect("location_list")

    return render(
        request,
        "management/locations/location_form.html",
        {"form": form, "is_create": False}
    )


@login_required(login_url="login")
@permission_required("web.delete_location", raise_exception=True)
@require_http_methods(["GET", "POST"])
def location_delete(request, pk):
    location = get_object_or_404(Location, pk=pk)

    form = LocationDeleteForm(
        request.POST if request.method == "POST" else None,
        location=location,
    )

    if request.method == "POST" and form.is_valid():
        try:
            location.delete()
        except ProtectedError:
            messages.error(
                request,
                "No se puede eliminar esta localización porque tiene registros de stock asociados."
            )
        else:
            messages.success(
                request,
                "La localización se ha eliminado correctamente."
            )
            return redirect("location_list")

    return render(
        request,
        "management/locations/location_confirm_delete.html",
        {"location": location, "form": form}
    )


@login_required(login_url="login")
@permission_required("web.view_stock", raise_exception=True)
def stock_list(request):
    stocks = Stock.objects.select_related(
        "product",
        "location",
    ).order_by(
        "product__code",
        "location__code",
    )

    return render(
        request,
        "management/stock/stock_list.html",
        {"stocks": stocks},
    )


@login_required(login_url="login")
@permission_required("web.add_stock", raise_exception=True)
def stock_create(request):
    form = StockForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(
            request,
            "El registro de stock se ha creado correctamente.",
        )
        return redirect("stock_list")

    return render(
        request,
        "management/stock/stock_form.html",
        {"form": form, "is_create": True},
    )


@login_required(login_url="login")
@permission_required("web.change_stock", raise_exception=True)
def stock_update(request, pk):
    stock = get_object_or_404(Stock, pk=pk)
    form = StockForm(request.POST or None, instance=stock)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(
            request,
            "Los cambios se han guardado correctamente.",
        )
        return redirect("stock_list")

    return render(
        request,
        "management/stock/stock_form.html",
        {"form": form, "is_create": False},
    )


@login_required(login_url="login")
@permission_required("web.delete_stock", raise_exception=True)
@require_http_methods(["GET", "POST"])
def stock_delete(request, pk):
    stock = get_object_or_404(Stock, pk=pk)

    form = StockDeleteForm(
        request.POST if request.method == "POST" else None,
        stock=stock,
    )

    if request.method == "POST" and form.is_valid():
        stock.delete()
        messages.success(
            request,
            "El registro de stock se ha eliminado correctamente.",
        )
        return redirect("stock_list")

    return render(
        request,
        "management/stock/stock_confirm_delete.html",
        {"stock": stock, "form": form},
    )


def get_stock_availability():
    """
    Devuelve las localizaciones que tienen existencias
    para cada producto.

    Los UUID se convierten a texto para que json_script
    pueda serializar el diccionario.
    """

    availability = {}

    stock_entries = Stock.objects.filter(
        quantity__gt=0,
    ).values_list(
        "product_id",
        "location_id",
    )

    for product_id, location_id in stock_entries:
        product_key = str(product_id)

        availability.setdefault(product_key, []).append(
            str(location_id)
        )

    return availability


@login_required(login_url="login")
@permission_required("web.add_movement", raise_exception=True)
@require_http_methods(["GET", "POST"])
def movement_create(request):

    movement_form = MovementForm(
        request.POST if request.method == "POST" else None
    )

    if request.method == "POST":
        movement_valid = movement_form.is_valid()

        formset = MovementLineFormSet(
            request.POST,
            instance=movement_form.instance,
        )

        if movement_valid and formset.is_valid():
            movement = movement_form.save(commit=False)
            movement.created_by = request.user

            lines = formset.save(commit=False)

            try:
                register_movement(
                    movement=movement,
                    lines=lines,
                )

            except ValidationError as error:
                movement_form.add_error(None, error)

                # El servicio puede haber asignado identificadores
                # a los objetos antes de que la transacción se revierta.
                # Se reconstruye el formset con una instancia nueva
                # para que el formulario siga siendo de creación.
                movement_form.instance = Movement()

                formset = MovementLineFormSet(
                    request.POST,
                    instance=movement_form.instance,
                )

            else:
                messages.success(
                    request,
                    "El movimiento se ha registrado correctamente.",
                )
                return redirect("movement_create")

    else:
        formset = MovementLineFormSet(
            instance=movement_form.instance,
        )

    return render(
        request,
        "management/warehouse/movement_form.html",
        {
            "form": movement_form,
            "formset": formset,
            "stock_availability": get_stock_availability(),
        },
    )


@login_required(login_url="login")
@permission_required("web.view_stock", raise_exception=True)
def warehouse(request):

    # Obtenemos todas las localizaciones hoja, incluidas las vacías.
    leaf_locations = (
        Location.objects
        .filter(children__isnull=True)
        .select_related("parent")
        .prefetch_related(
            Prefetch(
                "stock_entries",
                queryset=(
                    Stock.objects
                    .filter(quantity__gt=0)
                    .select_related("product")
                    .order_by("product__code")
                ),
                to_attr="available_stock",
            )
        )
        .order_by("parent__code", "code")
    )

    # Agrupamos las subsecciones dentro de su localización principal.
    shelves_by_id = {}

    for location in leaf_locations:
        if location.parent_id:
            shelf_id = location.parent_id
            shelf_code = location.parent.code
            shelf_description = location.parent.description
        else:
            shelf_id = location.pk
            shelf_code = location.code
            shelf_description = location.description

        if shelf_id not in shelves_by_id:
            shelves_by_id[shelf_id] = {
                "code": shelf_code,
                "description": shelf_description,
                "compartments": [],
                "total_units": 0,
                "occupied_count": 0,
            }

        location.total_units = sum(
            stock.quantity for stock in location.available_stock
        )

        location.product_count = len(location.available_stock)
        location.is_occupied = location.total_units > 0

        shelf = shelves_by_id[shelf_id]
        shelf["compartments"].append(location)
        shelf["total_units"] += location.total_units

        if location.is_occupied:
            shelf["occupied_count"] += 1

    warehouse_shelves = list(shelves_by_id.values())

    context = {
        "warehouse_shelves": warehouse_shelves,
    }

    return render(
        request,
        "management/warehouse/warehouse.html",
        context,
    )

@login_required(login_url="login")
@permission_required("web.view_product", raise_exception=True)
def product_export(request):
    return export_products_csv()


@login_required(login_url="login")
@permission_required("web.view_provider", raise_exception=True)
def provider_export(request):
    return export_providers_csv()


@login_required(login_url="login")
@permission_required("web.view_location", raise_exception=True)
def location_export(request):
    return export_locations_csv()


@login_required(login_url="login")
@permission_required("web.view_stock", raise_exception=True)
def stock_export(request):
    return export_stock_csv()


@login_required(login_url="login")
@permission_required("web.view_stock", raise_exception=True)
def movement_export(request):
    return export_movements_csv()