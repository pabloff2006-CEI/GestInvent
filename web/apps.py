
"""Configura la aplicación web de GestInvent."""

from django.apps import AppConfig


class WebConfig(AppConfig):
    """Define la configuración de la aplicación web."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'web'
