"""Informes imprimibles de abonos (excepciones a RN-12): el del período (2026-11-30) y el saldo por cliente (2026-11-30)."""

from datetime import date
from typing import Any

from django.db.models import Count, Sum
from django.utils import timezone

from apps.abonos.models import TIPOS_ABONO, Abono, LineaAbono, UsoAbonos
from apps.abonos.recibo import empresa
from apps.abonos.serializers import AbonoSerializer, UsoAbonosSerializer
from apps.contactos.models import Contacto


def _total(filas: list[Any]) -> dict[str, int]:
    return {"cantidad": len(filas), "valor": sum(f.valor for f in filas)}


def _por_tipo_de_lineas(abonos: list[Abono]) -> dict[str, dict[str, int]]:
    """Por tipo cuenta los recibos que tienen alguna línea de ese tipo y suma el valor de esas líneas."""
    resultado: dict[str, dict[str, int]] = {}
    for tipo, _ in TIPOS_ABONO:
        lineas = [(a.pk, lin.valor) for a in abonos for lin in a.lineas.all() if lin.tipo == tipo]
        resultado[tipo] = {"cantidad": len({pk for pk, _ in lineas}), "valor": sum(v for _, v in lineas)}
    return resultado


def datos_informe(desde: date, hasta: date) -> dict[str, Any]:
    """Abonos recibidos y usos hechos en el período; el saldo pendiente es el de hoy, de todos los abonos activos."""
    abonos = list(
        Abono.objects.filter(fecha__date__range=(desde, hasta))
        .select_related("revision")
        .prefetch_related("lineas", "detalles_uso__uso__revision")
        .order_by("consecutivo")
    )
    usos = list(
        UsoAbonos.objects.filter(fecha__date__range=(desde, hasta))
        .select_related("revision")
        .prefetch_related("detalles__abono")
        .order_by("fecha", "id")
    )
    validos = [a for a in abonos if a.estado != "anulado"]
    pendiente = Abono.objects.filter(estado="activo", saldo__gt=0).aggregate(cantidad=Count("pk"), valor=Sum("saldo"))
    return {
        "empresa": empresa(),
        "desde": desde.isoformat(),
        "hasta": hasta.isoformat(),
        "resumen": {
            "recibidos": _total(validos),
            "recibidos_por_tipo": _por_tipo_de_lineas(validos),
            "anulados": _total([a for a in abonos if a.estado == "anulado"]),
            "usados": _total(usos),
            "usados_por_tipo": {t: _total([u for u in usos if u.tipo == t]) for t, _ in TIPOS_ABONO},
            "saldo_pendiente": {"cantidad": pendiente["cantidad"], "valor": pendiente["valor"] or 0},
        },
        "abonos": AbonoSerializer(abonos, many=True).data,
        "usos": UsoAbonosSerializer(usos, many=True).data,
    }


def datos_saldo_cliente(contacto: Contacto, generado_por: str) -> dict[str, Any]:
    """Todo el historial de abonos del cliente (recibos, líneas y usos) con el saldo de hoy, total y por moto."""
    abonos = list(
        Abono.objects.filter(contacto_id=contacto.nip)
        .select_related("revision")
        .prefetch_related("lineas", "detalles_uso__uso__revision")
        .order_by("consecutivo")
    )
    usos = list(
        UsoAbonos.objects.filter(contacto_id=contacto.nip)
        .select_related("revision")
        .prefetch_related("detalles__abono")
        .order_by("fecha", "id")
    )
    por_moto = (
        LineaAbono.objects.filter(abono__contacto_id=contacto.nip, abono__estado="activo", saldo__gt=0)
        .values("placa")
        .annotate(saldo=Sum("saldo"))
        .order_by("placa")
    )
    saldo_por_moto = [{"placa": fila["placa"], "saldo": fila["saldo"]} for fila in por_moto]
    return {
        "empresa": empresa(),
        "contacto": {
            "nip": contacto.nip,
            "nombre": contacto.nombre,
            "celular": contacto.celular,
            "correo": contacto.correo,
        },
        "generado_en": timezone.now().isoformat(),
        "generado_por": generado_por,
        "saldo_total": sum(fila["saldo"] for fila in saldo_por_moto),
        "saldo_por_moto": saldo_por_moto,
        "abonos": AbonoSerializer(abonos, many=True).data,
        "usos": UsoAbonosSerializer(usos, many=True).data,
    }
