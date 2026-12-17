from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import Product

def landing(request):
    return render(request, "landing/landing.html")

@login_required(login_url ="login")
def dashboard(request):
    return render(request, "management/dashboard/dashboard.html")

@login_required(login_url="login")
def product_list(request):
    products = Product.objects.select_related("provider").order_by("code")

    return render(
        request,
        "management/products/product_list.html",
        {"products": products}
    )