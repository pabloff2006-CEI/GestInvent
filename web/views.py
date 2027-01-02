
"""Vistas para la gestión del inventario y los movimientos de GestInvent."""

import csv
from uuid import UUID
import logging

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models.deletion import ProtectedError
from django.views.decorators.http import require_http_methods, require_POST
from django.db.models import Count, F, Prefetch, Sum, Q
from django.contrib.auth import get_user_model
from django.http import HttpResponse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.contrib.auth.views import LoginView
from django.urls import reverse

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
    MovementLine,
)

from .services import register_movement

from .exports import (
    export_products_csv,
    export_providers_csv,
    export_locations_csv,
    export_stock_csv,
    export_movements_csv,
)


logger = logging.getLogger(__name__)


class RoleBasedLoginView(LoginView):
    """Gestiona el inicio de sesión y la redirección según el rol del usuario."""

    def form_valid(self, form):
        """Registra el inicio de sesión correcto y procesa el formulario."""
        response = super().form_valid(form)

        logger.info(
            "Inicio de sesión correcto | usuario=%s",
            self.request.user.get_username()
        )

        return response

    def form_invalid(self, form):
        """Registra los intentos fallidos de inicio de sesión."""
        username = self.request.POST.get("username", "")

        logger.warning(
            "Inicio de sesión fallido | usuario=%s",
            username or "(no indicado)"
        )

        return super().form_invalid(form)

    def get_success_url(self):
        """Devuelve la URL de destino según el rol del usuario."""

        redirect_to = self.get_redirect_url()

        if redirect_to:
            return redirect_to

        if self.request.user.groups.filter(
            name="Instalador"
        ).exists():
            return reverse("installer_home")

        if self.request.user.groups.filter(
            name="Gestor"
        ).exists():
            return reverse("dashboard")

        return reverse("landing")


def landing(request):
    """Muestra la página de inicio de la aplicación."""
    return render(request, "landing/landing.html")


@login_required(login_url="login")
@permission_required("web.view_stock", raise_exception=True)
def dashboard(request):
    """Muestra el panel principal con el resumen del inventario."""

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


def custom_404(request, exception):
    """Muestra la página personalizada de error 404."""
    return render(
        request,
        "404.html",
        status=404,
    )


@login_required(login_url="login")
@permission_required("web.view_product", raise_exception=True)
def product_list(request):
    """Muestra el listado de productos."""
    products = Product.objects.select_related("provider").order_by("code")

    return render(
        request,
        "management/products/product_list.html",
        {"products": products}
    )


@login_required(login_url="login")
@permission_required("web.add_product", raise_exception=True)
def product_create(request):
    """Gestiona la creación de un producto."""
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
    """Gestiona la modificación de un producto existente."""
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
    """Gestiona la eliminación de un producto."""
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
    """Muestra el listado de proveedores."""
    providers = Provider.objects.order_by("name")

    return render(
        request,
        "management/providers/provider_list.html",
        {"providers": providers}
    )


@login_required(login_url="login")
@permission_required("web.add_provider", raise_exception=True)
def provider_create(request):
    """Gestiona la creación de un proveedor."""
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
    """Gestiona la modificación de un proveedor existente."""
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
    """Gestiona la eliminación de un proveedor."""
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
    """Muestra el listado de localizaciones."""
    locations = Location.objects.select_related("parent").order_by("code")

    return render(
        request,
        "management/locations/location_list.html",
        {"locations": locations}
    )


@login_required(login_url="login")
@permission_required("web.add_location", raise_exception=True)
def location_create(request):
    """Gestiona la creación de una localización."""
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
    """Gestiona la modificación de una localización existente."""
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
    """Gestiona la eliminación de una localización."""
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
    """Muestra el listado de registros de stock."""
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
    """Gestiona la creación de un registro de stock."""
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
    """Gestiona la modificación de un registro de stock."""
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
    """Gestiona la eliminación de un registro de stock."""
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
    """Devuelve las localizaciones que tienen existencias para cada producto."""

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
    """Gestiona el registro de movimientos de inventario."""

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

                logger.warning(
                    "Movimiento rechazado | usuario=%s | tipo=%s | motivo=%s",
                    request.user.get_username(),
                    movement_form.cleaned_data.get(
                        "movement_type",
                        "desconocido"
                    ),
                    "; ".join(error.messages)
                )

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
    """Muestra las localizaciones y las existencias disponibles del almacén."""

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
    """Exporta los productos en formato CSV."""
    return export_products_csv()


@login_required(login_url="login")
@permission_required("web.view_provider", raise_exception=True)
def provider_export(request):
    """Exporta los proveedores en formato CSV."""
    return export_providers_csv()


@login_required(login_url="login")
@permission_required("web.view_location", raise_exception=True)
def location_export(request):
    """Exporta las localizaciones en formato CSV."""
    return export_locations_csv()


@login_required(login_url="login")
@permission_required("web.view_stock", raise_exception=True)
def stock_export(request):
    """Exporta los registros de stock en formato CSV."""
    return export_stock_csv()


@login_required(login_url="login")
@permission_required("web.view_stock", raise_exception=True)
def movement_export(request):
    """Exporta los movimientos de inventario en formato CSV."""
    return export_movements_csv()


def get_pickup_lines(request):
    """Obtiene las líneas de recogida aplicando los filtros recibidos."""

    lines = (
        MovementLine.objects
        .filter(
            movement__source=Movement.Source.INSTALLER_PICKUP,
            movement__movement_type=Movement.Type.EXIT,
        )
        .select_related(
            "movement",
            "movement__created_by",
            "product",
            "origin",
        )
        .order_by("-movement__created_at", "product__code")
    )

    installer_id = request.GET.get("installer", "")
    product_id = request.GET.get("product", "")
    location_id = request.GET.get("location", "")

    date_from = parse_date(request.GET.get("date_from", ""))
    date_to = parse_date(request.GET.get("date_to", ""))

    try:
        installer_pk = int(installer_id)
    except (ValueError, TypeError):
        installer_pk = None

    try:
        product_pk = UUID(product_id)
    except (ValueError, TypeError, AttributeError):
        product_pk = None

    try:
        location_pk = UUID(location_id)
    except (ValueError, TypeError, AttributeError):
        location_pk = None

    if installer_pk is not None:
        lines = lines.filter(movement__created_by_id=installer_pk)

    if product_pk is not None:
        lines = lines.filter(product_id=product_pk)

    if location_pk is not None:
        lines = lines.filter(origin_id=location_pk)

    if date_from:
        lines = lines.filter(
            movement__created_at__date__gte=date_from
        )

    if date_to:
        lines = lines.filter(
            movement__created_at__date__lte=date_to
        )

    return lines


@login_required(login_url="login")
@permission_required("web.view_stock", raise_exception=True)
def pickup_list(request):
    """Muestra las recogidas de los instaladores y permite filtrarlas."""
    User = get_user_model()

    pickup_movements = Movement.objects.filter(
        source=Movement.Source.INSTALLER_PICKUP,
        movement_type=Movement.Type.EXIT,
    )

    installers = (
        User.objects
        .filter(inventory_movements__in=pickup_movements)
        .distinct()
        .order_by("username")
    )

    products = (
        Product.objects
        .filter(movement_lines__movement__in=pickup_movements)
        .distinct()
        .order_by("code")
    )

    locations = (
        Location.objects
        .filter(movement_origins__movement__in=pickup_movements)
        .distinct()
        .order_by("code")
    )

    pickup_lines = get_pickup_lines(request)

    context = {
        "pickup_lines": pickup_lines,
        "pickup_count": pickup_lines.count(),
        "installers": installers,
        "products": products,
        "locations": locations,
        "selected_installer": request.GET.get("installer", ""),
        "selected_product": request.GET.get("product", ""),
        "selected_location": request.GET.get("location", ""),
        "date_from": request.GET.get("date_from", ""),
        "date_to": request.GET.get("date_to", ""),
    }

    return render(
        request,
        "management/pickups/pickup_list.html",
        context,
    )


@login_required(login_url="login")
@permission_required("web.view_stock", raise_exception=True)
def pickup_export(request):
    """Exporta las recogidas de los instaladores en formato CSV."""
    pickup_lines = get_pickup_lines(request)

    response = HttpResponse(
        content_type="text/csv; charset=utf-8"
    )
    response["Content-Disposition"] = (
        'attachment; filename="recogidas.csv"'
    )

    response.write("\ufeff")

    writer = csv.writer(response, delimiter=";")

    writer.writerow([
        "Fecha y hora",
        "Instalador",
        "Código de producto",
        "Descripción del producto",
        "Cantidad",
        "Código de localización",
        "Localización",
    ])

    for line in pickup_lines:
        created_at = timezone.localtime(
            line.movement.created_at
        )

        writer.writerow([
            created_at.strftime("%d/%m/%Y %H:%M"),
            line.movement.created_by.username,
            line.product.code,
            line.product.description,
            line.quantity,
            line.origin.code if line.origin_id else "",
            line.origin.description if line.origin_id else "",
        ])

    return response


def is_installer(user):
    """Comprueba si el usuario pertenece al grupo de instaladores."""
    return user.groups.filter(name="Instalador").exists()


@login_required(login_url="login")
def installer_home(request):
    """Muestra al instalador los productos con existencias disponibles."""

    if not request.user.groups.filter(name="Instalador").exists():
        return redirect("dashboard")

    search_query = request.GET.get("q", "").strip()

    available_stock = (
        Stock.objects
        .filter(quantity__gt=0)
        .select_related(
            "location",
            "location__parent",
        )
        .order_by("location__code")
    )

    products = (
        Product.objects
        .filter(stock_entries__quantity__gt=0)
        .annotate(
            total_available=Sum("stock_entries__quantity")
        )
        .prefetch_related(
            Prefetch(
                "stock_entries",
                queryset=available_stock,
                to_attr="available_stock",
            )
        )
        .order_by("code")
    )

    if search_query:
        products = products.filter(
            Q(code__icontains=search_query)
            | Q(description__icontains=search_query)
        )

    products = list(products)

    context = {
        "products": products,
        "search_query": search_query,
        "product_count": len(products),
    }

    return render(
        request,
        "installer/installer_home.html",
        context,
    )


@login_required(login_url="login")
@require_POST
def installer_pickup(request, product_id):
    """Registra la recogida de productos realizada por un instalador."""

    if not request.user.groups.filter(name="Instalador").exists():
        return redirect("dashboard")

    product = get_object_or_404(
        Product,
        pk=product_id,
    )

    location_id = request.POST.get("location_id")
    quantity_value = request.POST.get("quantity")

    try:
        quantity = int(quantity_value)

        if quantity < 1:
            raise ValidationError(
                "La cantidad debe ser superior a cero."
            )

        stock = get_object_or_404(
            Stock,
            product=product,
            location_id=location_id,
            quantity__gt=0,
        )

        movement = Movement(
            movement_type=Movement.Type.EXIT,
            source=Movement.Source.INSTALLER_PICKUP,
            created_by=request.user,
        )

        line = MovementLine(
            product=product,
            quantity=quantity,
            origin=stock.location,
        )

        register_movement(
            movement=movement,
            lines=[line],
        )

        messages.success(
            request,
            f"Has recogido {quantity} unidad(es) de {product.description}."
        )

    except ValueError:
        messages.error(
            request,
            "Introduce una cantidad válida."
        )

    except ValidationError as error:
        messages.error(
            request,
            error.messages[0]
        )

    return redirect("installer_home")
