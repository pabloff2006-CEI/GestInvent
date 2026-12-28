from django.http import HttpResponseForbidden
from django.shortcuts import redirect


class RoleAccessMiddleware:

    MANAGER_PATHS = (
        "dashboard/",
        "productos/",
        "proveedores/",
        "localizaciones/",
        "stock/",
        "almacen/",
        "recogidas/",
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        if not request.user.is_authenticated:
            return self.get_response(request)

        path = request.path_info.lstrip("/")

        user_groups = set(
            request.user.groups.filter(
                name__in=["Gestor", "Instalador"]
            ).values_list("name", flat=True)
        )

        is_manager = "Gestor" in user_groups
        is_installer = "Instalador" in user_groups

        if path.startswith("admin/") and is_installer:
            return HttpResponseForbidden(
                "No tienes permiso para acceder a esta sección."
            )

        if path.startswith("instalador/"):

            if is_installer:
                return self.get_response(request)

            if is_manager:
                return redirect("dashboard")

            return HttpResponseForbidden(
                "No tienes un rol autorizado para acceder."
            )

        if any(
            path.startswith(prefix)
            for prefix in self.MANAGER_PATHS
        ):

            if is_manager:
                return self.get_response(request)

            if is_installer:
                return redirect("installer_home")

            return HttpResponseForbidden(
                "No tienes un rol autorizado para acceder."
            )

        return self.get_response(request)