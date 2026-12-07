"""Corregir la placa de una RTM o un SOAT digitada mal. No se borra nada: la moto vieja queda donde esté."""

import re

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.request import Request

from apps.abonos.models import Abono, LineaAbono, UsoAbonos
from apps.comun.llaves import cambiar_llave
from apps.comun.vistas import auditar
from apps.llamadas.models import LlamadaRtm, LlamadaSoat
from apps.revisiones.models import Revision, Soat
from apps.vehiculos.models import Moto
from apps.vehiculos.serializers import normalizar_placa

PATRON_PLACA = re.compile(r"[A-Z0-9]{5,6}")


def _campo(documento: Revision | Soat) -> str:
    return "revision" if isinstance(documento, Revision) else "soat"


def _otros_registros(moto: Moto, documento: Revision | Soat) -> bool:
    """La moto tiene RTM, SOAT, abonos, usos o llamadas distintos del documento que se corrige."""
    campo = _campo(documento)
    otras_rtm = Revision.objects.filter(moto_id=moto.placa)
    otros_soat = Soat.objects.filter(moto_id=moto.placa)
    if isinstance(documento, Revision):
        otras_rtm = otras_rtm.exclude(pk=documento.pk)
    else:
        otros_soat = otros_soat.exclude(pk=documento.pk)
    propios = {campo: documento}
    return (
        otras_rtm.exists()
        or otros_soat.exists()
        or Abono.objects.filter(moto_id=moto.placa).exclude(**propios).exists()
        or LineaAbono.objects.filter(moto_id=moto.placa).exclude(abono__in=Abono.objects.filter(**propios)).exists()
        or UsoAbonos.objects.filter(moto_id=moto.placa).exclude(**propios).exists()
        or LlamadaRtm.objects.filter(moto_id=moto.placa).exists()
        or LlamadaSoat.objects.filter(moto_id=moto.placa).exists()
    )


def _sin_registros(moto: Moto) -> bool:
    """Después de moverlo, la moto no tiene ningún registro asociado."""
    return not (
        Revision.objects.filter(moto_id=moto.placa).exists()
        or Soat.objects.filter(moto_id=moto.placa).exists()
        or Abono.objects.filter(moto_id=moto.placa).exists()
        or LineaAbono.objects.filter(moto_id=moto.placa).exists()
        or UsoAbonos.objects.filter(moto_id=moto.placa).exists()
        or LlamadaRtm.objects.filter(moto_id=moto.placa).exists()
        or LlamadaSoat.objects.filter(moto_id=moto.placa).exists()
    )


def _mover_abonos(documento: Revision | Soat, vieja: str | None, nueva: str) -> None:
    """Los abonos, líneas y usos que apuntan al documento pasan a la moto nueva (el recibo impreso no cambia)."""
    propios = {_campo(documento): documento}
    abonos = Abono.objects.filter(**propios)
    LineaAbono.objects.filter(abono__in=abonos, moto_id=vieja).update(moto_id=nueva)
    abonos.update(moto_id=nueva)
    UsoAbonos.objects.filter(**propios).update(moto_id=nueva, placa=nueva)


def _corregir_placa(documento: Revision | Soat, placa_nueva: str, request: Request) -> Revision | Soat:
    """Pasa la RTM o el SOAT a la placa correcta. El atributo `moto_anterior_sin_registros` indica el aviso."""
    nueva = normalizar_placa(placa_nueva)
    vieja = documento.moto_id
    if not nueva:
        raise serializers.ValidationError({"placa": ["Escriba la placa."]})
    if nueva == vieja:
        raise serializers.ValidationError({"placa": ["La placa nueva es igual a la actual."]})
    if not PATRON_PLACA.fullmatch(nueva) and not Moto.objects.filter(pk=nueva).exists():
        raise serializers.ValidationError(
            {"placa": ["La placa debe tener 5 o 6 letras y números, por ejemplo ABC12D."]}
        )
    ahora = timezone.now()
    quien = getattr(request.user, "nombre", "") or getattr(request.user, "nip", "")
    with transaction.atomic():
        moto_vieja = Moto.objects.select_for_update().filter(pk=vieja).first() if vieja else None
        if Moto.objects.filter(pk=nueva).exists():
            _mover_abonos(documento, vieja, nueva)
            type(documento).objects.filter(pk=documento.pk).update(moto_id=nueva)
        elif moto_vieja is None:
            raise serializers.ValidationError({"placa": ["No existe una moto con esa placa."]})
        elif not _otros_registros(moto_vieja, documento):
            cambiar_llave(moto_vieja, nueva)
            UsoAbonos.objects.filter(moto_id=nueva, placa=vieja).update(placa=nueva)
        else:
            Moto.objects.create(
                placa=nueva,
                marca=moto_vieja.marca,
                linea=moto_vieja.linea,
                tipo_vehiculo=moto_vieja.tipo_vehiculo,
                cilindraje=moto_vieja.cilindraje,
                observacion=moto_vieja.observacion,
                contacto_id=moto_vieja.contacto_id,
                creado_en=ahora,
                creado_por=quien,
                actualizado_en=ahora,
                actualizado_por=quien,
            )
            _mover_abonos(documento, vieja, nueva)
            type(documento).objects.filter(pk=documento.pk).update(moto_id=nueva)
        actualizado = type(documento).objects.get(pk=documento.pk)
        actualizado.actualizado_en = ahora
        actualizado.actualizado_por = quien
        actualizado.save(update_fields=["actualizado_en", "actualizado_por"])
        auditar(request, "corregir_placa", actualizado, {"placa": [vieja, nueva]})
        antigua = Moto.objects.filter(pk=vieja).first()
        actualizado.moto_anterior_sin_registros = antigua is not None and _sin_registros(antigua)  # type: ignore[union-attr]
    return actualizado


def corregir_placa(documento: Revision | Soat, placa_nueva: str, request: Request) -> Revision | Soat:
    """Igual que `_corregir_placa`; si otra petición creó la placa a la vez, responde 422 y no un error 500."""
    try:
        return _corregir_placa(documento, placa_nueva, request)
    except IntegrityError as error:
        raise serializers.ValidationError({"placa": ["Ya existe una moto con esa placa: intente de nuevo."]}) from error
