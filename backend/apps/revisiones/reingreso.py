"""Reingreso: una RTM rechazada se completa, en la misma fila, dentro de los 15 días siguientes a la revisión."""

from typing import Any

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.request import Request

from apps.comun.excepciones import Conflicto
from apps.comun.serializers import EstrictoMixin
from apps.comun.vistas import _nombre_usuario, auditar
from apps.revisiones.models import DIAS_REINGRESO, ESTADOS_MANUALES, RESULTADOS, Revision
from apps.revisiones.serializers import (
    CAMPOS_RUNT,
    _conflicto_de_certificado,
    normalizar_certificado,
    sugerir_vencimiento,
)

CAMPOS_DEL_CERTIFICADO = ("certificado", "fecha_venc_certificado", *CAMPOS_RUNT, "fecha_registro_runt")


class ReingresoSerializer(EstrictoMixin, serializers.Serializer):  # type: ignore[type-arg]
    resultado = serializers.ChoiceField(choices=RESULTADOS)
    fecha_reingreso = serializers.DateField()
    certificado = serializers.CharField(max_length=45, required=False, allow_null=True, allow_blank=True)
    fecha_venc_certificado = serializers.DateField(required=False, allow_null=True)
    nro_autodeclaracion_runt = serializers.CharField(max_length=50, required=False, allow_blank=True)
    nro_solicitud_runt = serializers.CharField(max_length=50, required=False, allow_blank=True)
    nro_certificado_runt = serializers.CharField(max_length=50, required=False, allow_blank=True)
    fecha_registro_runt = serializers.DateField(required=False, allow_null=True)

    def validate_certificado(self, valor: str | None) -> str | None:
        return normalizar_certificado(valor)

    def validate(self, datos: dict[str, Any]) -> dict[str, Any]:
        if datos["fecha_reingreso"] > timezone.localdate():
            raise serializers.ValidationError({"fecha_reingreso": ["La fecha del reingreso no puede ser futura."]})
        if datos["resultado"] == "APROBADA":
            if not datos.get("certificado"):
                raise serializers.ValidationError({"certificado": ["El número de certificado es obligatorio."]})
            vence = datos.get("fecha_venc_certificado")
            if vence is not None and vence <= datos["fecha_reingreso"]:
                raise serializers.ValidationError(
                    {"fecha_venc_certificado": ["El vencimiento debe ser posterior a la fecha del certificado."]}
                )
            return datos
        sobran = {
            campo: ["Un reingreso rechazado no lleva este dato."]
            for campo in CAMPOS_DEL_CERTIFICADO
            if datos.get(campo) not in (None, "")
        }
        if sobran:
            raise serializers.ValidationError(sobran)
        return datos


def registrar_reingreso(revision: Revision, datos: dict[str, Any], request: Request) -> Revision:
    """Completa la RTM rechazada con el resultado del reingreso. No cambia `fecha_revision` (el SARLAFT cuenta una vez)."""
    with transaction.atomic():
        rtm = Revision.objects.select_for_update().get(pk=revision.pk)
        if (
            rtm.resultado != "RECHAZADA"
            or rtm.estado in ESTADOS_MANUALES
            or rtm.fecha_reingreso is not None
            or rtm.fecha_revision is None
        ):
            raise Conflicto("Esta revisión no admite reingreso.")
        fecha = datos["fecha_reingreso"]
        if fecha < rtm.fecha_revision:
            raise serializers.ValidationError(
                {"fecha_reingreso": ["La fecha del reingreso no puede ser anterior a la de la revisión."]}
            )
        if (fecha - rtm.fecha_revision).days > DIAS_REINGRESO:
            raise Conflicto(f"Pasaron más de {DIAS_REINGRESO} días desde el rechazo: registre una RTM nueva.")
        cambios: dict[str, Any] = {"resultado": datos["resultado"], "fecha_reingreso": fecha}
        if datos["resultado"] == "APROBADA":
            certificado = datos["certificado"]
            if Revision.objects.filter(certificado=certificado).exclude(pk=rtm.pk).exists():
                raise Conflicto("Ya existe una revisión con ese certificado.")
            rtm.resultado = "APROBADA"
            rtm.certificado = certificado
            rtm.fecha_certificado = fecha
            rtm.fecha_venc_certificado = datos.get("fecha_venc_certificado") or sugerir_vencimiento(fecha)
            for campo in (*CAMPOS_RUNT, "fecha_registro_runt"):
                if datos.get(campo):
                    setattr(rtm, campo, datos[campo])
            cambios |= {
                campo: getattr(rtm, campo) for campo in ("certificado", "fecha_certificado", "fecha_venc_certificado")
            }
            cambios |= {campo: datos[campo] for campo in (*CAMPOS_RUNT, "fecha_registro_runt") if datos.get(campo)}
        rtm.fecha_reingreso = fecha
        rtm.actualizado_en = timezone.now()
        rtm.actualizado_por = _nombre_usuario(request)
        try:
            with transaction.atomic():
                rtm.save()
        except IntegrityError as error:
            raise _conflicto_de_certificado(error) from error
        auditar(request, "reingreso", rtm, cambios)
    return rtm
