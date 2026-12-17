
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages
from django.db.models.deletion import ProtectedError
from django.views.decorators.http import require_http_methods

from .forms import ProductForm, ProductDeleteForm
from .models import Product


def landing(request):
    return render(request, "landing/landing.html")


@login_required(login_url="login")
def dashboard(request):
    return render(request, "management/dashboard/dashboard.html")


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
