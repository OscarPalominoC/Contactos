"""Llamada conjunta de RTM y SOAT: si los dos vencen el mismo día, la llamada realizada cuenta para ambos.

Al quedar «realizada» una llamada de RTM (o de SOAT), si la misma placa tiene un SOAT (o una RTM) vigente que
vence ese mismo día, se registra también como realizada en la bitácora del otro canal: así sale de las dos listas
de pendientes y aparece en los dos historiales. Los intentos sin éxito no se copian.
"""

from django.db import transaction
from django.utils import timezone
from rest_framework.request import Request

from apps.comun.vistas import auditar
from apps.llamadas.models import LlamadaRtm, LlamadaSoat
from apps.llamadas.por_llamar import Canal, otro_canal, vence_el_mismo_dia
from apps.llamadas.serializers import agregar_intento


def registrar_conjunta(request: Request, canal: Canal, llamada: LlamadaRtm | LlamadaSoat) -> None:
    if llamada.estado != "realizada":
        return
    otro = otro_canal(canal)
    if not vence_el_mismo_dia(otro, llamada.moto_id, llamada.fecha).exists():
        return
    nota = f"Realizada junto con la llamada de {canal.nombre} (vencen el mismo día)."
    quien = llamada.usuario
    ahora = timezone.now()
    with transaction.atomic():
        existente = otro.llamada.objects.select_for_update().filter(pk=llamada.pk).first()
        if existente is None:
            nueva = otro.llamada.objects.create(
                id=llamada.pk,
                moto_id=llamada.moto_id,
                fecha=llamada.fecha,
                motivo_llamada=otro.motivo,
                estado="realizada",
                observacion=nota,
                usuario=quien,
                num_llamadas=1,
                intentos=agregar_intento(""),
                creado_en=ahora,
                actualizado_en=ahora,
                creado_por=quien,
                actualizado_por=quien,
            )
            auditar(request, "crear", nueva, {"estado": "realizada", "conjunta_con": canal.nombre})
        elif existente.estado != "realizada":
            existente.estado = "realizada"
            existente.observacion = f"{existente.observacion}\n{nota}".strip()
            existente.num_llamadas += 1
            existente.intentos = agregar_intento(existente.intentos)
            existente.usuario = quien
            existente.actualizado_en = ahora
            existente.actualizado_por = quien
            existente.save()
            auditar(request, "actualizar", existente, {"estado": "realizada", "conjunta_con": canal.nombre})
