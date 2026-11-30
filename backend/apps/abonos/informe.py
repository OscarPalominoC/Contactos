"""Informe de abonos del período (excepción a RN-12 aprobada el 2026-11-30): resumen y detalle para imprimir."""

from datetime import date
from typing import Any

from django.db.models import Count, Sum

from apps.abonos.models import TIPOS_ABONO, Abono, UsoAbonos
from apps.abonos.recibo import EMPRESA
from apps.abonos.serializers import AbonoSerializer, UsoAbonosSerializer


def _total(filas: list[Any]) -> dict[str, int]:
    return {"cantidad": len(filas), "valor": sum(f.valor for f in filas)}


def datos_informe(desde: date, hasta: date) -> dict[str, Any]:
    """Abonos recibidos y usos hechos en el período; el saldo pendiente es el de hoy, de todos los abonos activos."""
    abonos = list(
        Abono.objects.filter(fecha__date__range=(desde, hasta))
        .prefetch_related("detalles_uso__uso")
        .order_by("consecutivo")
    )
    usos = list(
        UsoAbonos.objects.filter(fecha__date__range=(desde, hasta))
        .prefetch_related("detalles__abono")
        .order_by("fecha", "id")
    )
    validos = [a for a in abonos if a.estado != "anulado"]
    pendiente = Abono.objects.filter(estado="activo", saldo__gt=0).aggregate(cantidad=Count("pk"), valor=Sum("saldo"))
    return {
        "empresa": EMPRESA,
        "desde": desde.isoformat(),
        "hasta": hasta.isoformat(),
        "resumen": {
            "recibidos": _total(validos),
            "recibidos_por_tipo": {t: _total([a for a in validos if a.tipo == t]) for t, _ in TIPOS_ABONO},
            "anulados": _total([a for a in abonos if a.estado == "anulado"]),
            "usados": _total(usos),
            "usados_por_tipo": {t: _total([u for u in usos if u.tipo == t]) for t, _ in TIPOS_ABONO},
            "saldo_pendiente": {"cantidad": pendiente["cantidad"], "valor": pendiente["valor"] or 0},
        },
        "abonos": AbonoSerializer(abonos, many=True).data,
        "usos": UsoAbonosSerializer(usos, many=True).data,
    }
