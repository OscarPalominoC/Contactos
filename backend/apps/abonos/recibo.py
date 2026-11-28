"""Datos del recibo de abono: los mismos del recibo físico de CHECK LTDA."""

from typing import Any

from apps.abonos.models import Abono
from apps.abonos.serializers import AbonoSerializer

EMPRESA = {
    "nombre": "CHECK LTDA.",
    "nit": "900.225.272-8",
    "direccion": "Carrera 4a No. 51-11/17 Sector Comercial",
    "ciudad": "Barrancabermeja",
    "telefonos": "607 6111581 - 607 6224466",
    "celular": "320 802 2087",
}
LEYENDA = "NO SE HACE DEVOLUCIÓN DE DINERO"


def datos_recibo(abono: Abono) -> dict[str, Any]:
    return {
        "empresa": EMPRESA,
        "leyenda": LEYENDA,
        "abono": AbonoSerializer(abono).data,
        "valor_soat": abono.valor if abono.tipo == "soat" else None,
        "valor_rtm": abono.valor if abono.tipo == "rtm" else None,
        "total": abono.valor,
    }
