"""
URL configuration for gestinvent_core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
import os
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.urls import path, re_path
from django.views.static import serve

from web import views


urlpatterns = [
    path("admin/", admin.site.urls),

    path("", views.landing, name="landing"),

    path(
        "login/",
        views.RoleBasedLoginView.as_view(
            template_name="authentication/login.html",
            redirect_authenticated_user=True,
        ),
        name="login",
    ),

    path(
        "logout/",
        auth_views.LogoutView.as_view(next_page="landing"),
        name="logout",
    ),

    path("dashboard/", views.dashboard, name="dashboard"),

    path(
        "instalador/",
        views.installer_home,
        name="installer_home",
    ),

    ################################
    #          PRODUCTOS           #
    ################################

    path("productos/", views.product_list, name="product_list"),

    path("productos/nuevo/", views.product_create, name="product_create"),

    path(
        "productos/<uuid:pk>/editar/",
        views.product_update,
        name="product_update",
    ),

    path(
        "productos/<uuid:pk>/eliminar/",
        views.product_delete,
        name="product_delete",
    ),

    path(
        "productos/exportar/",
        views.product_export,
        name="product_export",
    ),

    #################################
    #          PROVEEDORES          #
    #################################

    path("proveedores/", views.provider_list, name="provider_list"),
    path("proveedores/nuevo/", views.provider_create, name="provider_create"),
    path(
        "proveedores/<uuid:pk>/editar/",
        views.provider_update,
        name="provider_update",
    ),
    path(
        "proveedores/<uuid:pk>/eliminar/",
        views.provider_delete,
        name="provider_delete",
    ),

    path(
        "proveedores/exportar/",
        views.provider_export,
        name="provider_export",
    ),

    #####################################
    #          LOCALIZACIONES           #
    #####################################

    path("localizaciones/", views.location_list, name="location_list"),
    path("localizaciones/nueva/", views.location_create, name="location_create"),
    path(
        "localizaciones/<uuid:pk>/editar/",
        views.location_update,
        name="location_update",
    ),
    path(
        "localizaciones/<uuid:pk>/eliminar/",
        views.location_delete,
        name="location_delete",
    ),

    path(
        "localizaciones/exportar/",
        views.location_export,
        name="location_export",
    ),

    ############################
    #          STOCK           #
    ############################

    path("stock/", views.stock_list, name="stock_list"),
    path("stock/nuevo/", views.stock_create, name="stock_create"),
    path("stock/<uuid:pk>/editar/", views.stock_update, name="stock_update"),
    path("stock/<uuid:pk>/eliminar/", views.stock_delete, name="stock_delete"),

    path(
        "stock/exportar/",
        views.stock_export,
        name="stock_export",
    ),

    ################################
    #         MOVIMIENTOS          #
    ################################

    path(
        "almacen/movimientos/nuevo/",
        views.movement_create,
        name="movement_create",
    ),

    ###############################
    #           ALMACEN           #
    ###############################

    path("almacen/", views.warehouse, name="warehouse"),

    path(
        "almacen/exportar-movimientos/",
        views.movement_export,
        name="movement_export",
    ),

    #################################
    #           RECOGIDAS           #
    #################################
    path("recogidas/", views.pickup_list, name="pickup_list"),
    path("recogidas/exportar/", views.pickup_export, name="pickup_export"),


    ##################################
    #           INSTALADOR           #
    ##################################

    path(
        "instalador/recoger/<uuid:product_id>/",
        views.installer_pickup,
        name="installer_pickup",
    ),

]

if os.environ.get("DJANGO_SERVE_STATIC", "False").lower() == "true":
    urlpatterns += [
        re_path(
            r"^static/(?P<path>.*)$",
            serve,
            {
                "document_root": settings.BASE_DIR / "web" / "static",
            },
        ),
    ]


handler404 = "web.views.custom_404"