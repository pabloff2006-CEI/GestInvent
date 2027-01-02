
"""Controla el acceso a las rutas según el rol del usuario."""

import logging

from django.http import HttpResponseForbidden
from django.shortcuts import redirect


logger = logging.getLogger(__name__)


class RoleAccessMiddleware:
    """Restringe el acceso a las secciones según el grupo del usuario."""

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
        """Inicializa el middleware con la siguiente respuesta."""

        self.get_response = get_response

    def __call__(self, request):
        """Comprueba los permisos del usuario antes de procesar la petición."""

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

        username = request.user.get_username()

        if path.startswith("admin/") and is_installer:

            logger.warning(
                "Acceso denegado | usuario=%s | ruta=%s | motivo=acceso al administrador",
                username,
                path
            )

            return HttpResponseForbidden(
                "No tienes permiso para acceder a esta sección."
            )

        if path.startswith("instalador/"):

            if is_installer:
                return self.get_response(request)

            if is_manager:
                return redirect("dashboard")

            logger.warning(
                "Acceso denegado | usuario=%s | ruta=%s | motivo=rol no autorizado",
                username,
                path
            )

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

                logger.warning(
                    "Acceso denegado | usuario=%s | ruta=%s | motivo=instalador intenta acceder a gestión",
                    username,
                    path
                )

                return redirect("installer_home")

            logger.warning(
                "Acceso denegado | usuario=%s | ruta=%s | motivo=rol no autorizado",
                username,
                path
            )

            return HttpResponseForbidden(
                "No tienes un rol autorizado para acceder."
            )

        return self.get_response(request)
