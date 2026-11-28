from typing import Any

from django.contrib import admin
from django.http import HttpRequest

from apps.abonos.models import Abono


@admin.register(Abono)
class AbonoAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    """Solo consulta: los abonos se crean, usan y anulan desde la aplicación."""

    list_display = ("consecutivo", "fecha", "tipo", "placa", "nombre_cliente", "valor", "estado")
    list_filter = ("tipo", "estado")
    search_fields = ("consecutivo", "placa", "cedula")
    list_per_page = 50

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False
