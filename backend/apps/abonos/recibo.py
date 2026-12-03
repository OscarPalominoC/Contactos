"""Datos del recibo de abono: los mismos del recibo físico de CHECK LTDA., con la dirección de cada sede."""

from typing import Any

from django.conf import settings

from apps.abonos.models import Abono
from apps.abonos.serializers import AbonoSerializer

_CHECK_LTDA = {"nombre": "CHECK LTDA.", "nit": "900.225.272-8", "ciudad": "Barrancabermeja"}
# Encabezado por sede (EMPRESA). `telefonos` vacío: la sede no tiene teléfonos fijos y la línea no se imprime.
EMPRESAS_RECIBO: dict[str, dict[str, str]] = {
    "check_motos": {
        **_CHECK_LTDA,
        "direccion": "Carrera 4a No. 51-11/17 Sector Comercial",
        "telefonos": "607 6111581 - 607 6224466",
        "celular": "320 802 2087",
    },
    "motoestetica": {
        **_CHECK_LTDA,
        "direccion": "Cra. 28 #46-54 Barrio Palmira",
        "telefonos": "",
        "celular": "323 242 5951 - 320 802 0798",
    },
}


def empresa(sede: str | None = None) -> dict[str, str]:
    """Encabezado de la sede dada; sin sede, el de la sede de este servidor (EMPRESA)."""
    return EMPRESAS_RECIBO[sede or settings.EMPRESA]


LEYENDA = "NO SE HACE DEVOLUCIÓN DE DINERO"


def datos_recibo(abono: Abono) -> dict[str, Any]:
    return {
        "empresa": empresa(abono.sede),  # la sede donde se hizo el recibo
        "leyenda": LEYENDA,
        "abono": AbonoSerializer(abono).data,
        "valor_soat": _suma(abono, "soat"),
        "valor_rtm": _suma(abono, "rtm"),
        "total": abono.valor,
    }


def _suma(abono: Abono, tipo: str) -> int | None:
    """Total de las líneas de ese tipo; None si el recibo no tiene líneas de ese tipo."""
    valores = [lin.valor for lin in abono.lineas.all() if lin.tipo == tipo]
    return sum(valores) if valores else None
