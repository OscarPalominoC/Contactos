"""Consecutivo de recibos sin huecos ni repetidos y uso de los abonos (hacer efectivo una RTM o un SOAT)."""

from typing import Any

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from apps.abonos.models import Abono, ContadorRecibo, DetalleUsoAbono, LineaAbono, UsoAbonos
from apps.contactos.models import Contacto
from apps.revisiones.models import Revision, Soat
from apps.vehiculos.models import Moto


def siguiente_consecutivo() -> int:
    """Toma el siguiente número bloqueando la fila del contador hasta que termine la transacción.

    Si la transacción falla, el número no se consume (no quedan huecos). Debe llamarse dentro de `atomic`.
    """
    if not transaction.get_connection().in_atomic_block:
        raise RuntimeError("siguiente_consecutivo() debe ejecutarse dentro de transaction.atomic().")
    contador, _ = ContadorRecibo.objects.select_for_update().get_or_create(pk=1)
    contador.ultimo += 1
    contador.save(update_fields=["ultimo"])
    return contador.ultimo


def formatear_pesos(valor: int) -> str:
    return "$ " + f"{valor:,}".replace(",", ".")


def hacer_efectivo(
    *,
    contacto: Contacto,
    moto: Moto,
    tipo: str,
    modo: str,
    valor: int | None,
    por_moto: list[dict[str, Any]],
    revision: Revision | None,
    soat: Soat | None,
    observacion: str,
    usuario: str,
) -> UsoAbonos:
    """Toma el dinero de las líneas activas de los abonos del cliente, del recibo más antiguo al más nuevo.

    En modo general se toma `valor` de todas sus líneas; en modo por moto, de las líneas de cada placa lo que se
    indique. Abonos y líneas se bloquean para que dos usos simultáneos no gasten el mismo saldo. Debe llamarse dentro
    de `atomic`.
    """
    abonos = {
        a.pk: a
        for a in Abono.objects.select_for_update().filter(contacto_id=contacto.nip, estado="activo", saldo__gt=0)
    }
    activos = list(
        LineaAbono.objects.select_for_update().filter(abono_id__in=abonos, saldo__gt=0).order_by("abono_id", "id")
    )
    if modo == "general":
        disponible = sum(a.saldo for a in activos)
        if (valor or 0) > disponible:
            raise serializers.ValidationError(
                {"valor": [f"El cliente solo tiene {formatear_pesos(disponible)} disponibles en abonos."]}
            )
        pedidos = [(activos, valor or 0)]
    else:
        pedidos = []
        for fila in por_moto:
            de_la_moto = [a for a in activos if a.placa == fila["placa"]]
            disponible = sum(a.saldo for a in de_la_moto)
            if fila["valor"] > disponible:
                raise serializers.ValidationError(
                    {"por_moto": [f"La moto {fila['placa']} solo tiene {formatear_pesos(disponible)} disponibles."]}
                )
            pedidos.append((de_la_moto, fila["valor"]))

    ahora = timezone.now()
    uso = UsoAbonos.objects.create(
        fecha=ahora,
        contacto=contacto,
        nombre_cliente=contacto.nombre,
        tipo=tipo,
        moto=moto,
        placa=moto.placa,
        revision=revision,
        soat=soat,
        modo=modo,
        valor=sum(pendiente for _, pendiente in pedidos),
        observacion=observacion,
        usado_por=usuario,
        sede=settings.EMPRESA,
        creado_en=ahora,
        actualizado_en=ahora,
        creado_por=usuario,
        actualizado_por=usuario,
    )
    detalles: list[DetalleUsoAbono] = []
    tocados: dict[int, Abono] = {}
    for lineas, pendiente in pedidos:
        for linea in lineas:
            if pendiente == 0:
                break
            tomado = min(linea.saldo, pendiente)
            pendiente -= tomado
            linea.saldo -= tomado
            linea.save(update_fields=["saldo"])
            abono = abonos[linea.abono_id]
            abono.saldo -= tomado
            tocados[abono.pk] = abono
            detalles.append(DetalleUsoAbono(uso=uso, abono=abono, linea=linea, valor=tomado, saldo_despues=linea.saldo))
    for abono in tocados.values():
        abono.actualizado_en = ahora
        abono.actualizado_por = usuario
        if abono.saldo == 0:
            abono.estado = "usado"
            abono.usado_en = ahora
            abono.usado_por = usuario
            abono.observacion_uso = observacion
        abono.save()
    DetalleUsoAbono.objects.bulk_create(detalles)
    return uso
