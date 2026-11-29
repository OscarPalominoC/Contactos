"""Serializers de abonos."""

from typing import Any

from django.conf import settings
from django.utils import timezone
from rest_framework import serializers

from apps.abonos.models import Abono
from apps.abonos.servicios import siguiente_consecutivo
from apps.comun.letras import numero_a_letras
from apps.comun.serializers import EstrictoMixin, SerializerEstricto
from apps.contactos.models import Contacto
from apps.revisiones.models import Revision, Soat
from apps.vehiculos.models import Moto
from apps.vehiculos.serializers import normalizar_placa

VALOR_MAXIMO = 999_999_999


class AbonoSerializer(serializers.ModelSerializer):  # type: ignore[type-arg]
    tipo_nombre = serializers.CharField(source="get_tipo_display", read_only=True)
    estado_nombre = serializers.CharField(source="get_estado_display", read_only=True)
    sede_nombre = serializers.CharField(source="get_sede_display", read_only=True)
    nip_contacto = serializers.CharField(source="contacto_id", read_only=True)
    revision = serializers.CharField(source="revision_id", read_only=True, allow_null=True)
    soat = serializers.CharField(source="soat_id", read_only=True, allow_null=True)

    class Meta:
        model = Abono
        fields = [
            "consecutivo",
            "fecha",
            "tipo",
            "tipo_nombre",
            "placa",
            "nip_contacto",
            "nombre_cliente",
            "cedula",
            "tipo_vehiculo",
            "valor",
            "valor_letras",
            "estado",
            "estado_nombre",
            "sede",
            "sede_nombre",
            "usado_en",
            "usado_por",
            "observacion_uso",
            "revision",
            "soat",
            "anulado_en",
            "anulado_por",
            "motivo_anulacion",
            "creado_en",
            "actualizado_en",
            "creado_por",
            "actualizado_por",
        ]
        read_only_fields = fields


class AbonoEscrituraSerializer(SerializerEstricto):
    """Solo se eligen el tipo, la placa y el valor; lo demás (fecha, consecutivo, letras, cliente) se llena solo."""

    placa = serializers.CharField(max_length=10, write_only=True)
    valor = serializers.IntegerField(min_value=1, max_value=VALOR_MAXIMO)

    class Meta:
        model = Abono
        fields = ["tipo", "placa", "valor"]

    def validate_placa(self, valor: str) -> Moto:
        moto = Moto.objects.filter(placa=normalizar_placa(valor)).first()
        if moto is None:
            raise serializers.ValidationError("No existe una moto con esa placa.")
        return moto

    def create(self, datos: dict[str, Any]) -> Abono:
        moto: Moto = datos.pop("placa")
        contacto = Contacto.objects.filter(nip=moto.contacto_id).first()
        abono: Abono = Abono.objects.create(
            **datos,
            consecutivo=siguiente_consecutivo(),
            fecha=timezone.now(),
            moto=moto,
            contacto_id=moto.contacto_id,
            nombre_cliente=contacto.nombre if contacto else "",
            cedula=moto.contacto_id,
            placa=moto.placa,
            tipo_vehiculo=moto.get_tipo_vehiculo_display() if moto.tipo_vehiculo else "",
            valor_letras=numero_a_letras(datos["valor"]),
            sede=settings.EMPRESA,
        )
        return abono


class AnularAbonoSerializer(EstrictoMixin, serializers.Serializer):  # type: ignore[type-arg]
    motivo = serializers.CharField(max_length=500, allow_blank=True)

    def validate_motivo(self, valor: str) -> str:
        if not valor.strip():
            raise serializers.ValidationError("Escriba el motivo de la anulación.")
        return valor.strip()


class UsarAbonoSerializer(EstrictoMixin, serializers.Serializer):  # type: ignore[type-arg]
    """Uso del abono para pagar la RTM o el SOAT; el documento pagado es opcional pero debe ser de la misma moto."""

    revision = serializers.CharField(max_length=45, required=False, allow_blank=True)
    soat = serializers.CharField(max_length=255, required=False, allow_blank=True)
    observacion = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")

    def validate(self, datos: dict[str, Any]) -> dict[str, Any]:
        abono: Abono = self.context["abono"]
        certificado = (datos.pop("revision", "") or "").strip().upper()
        poliza = (datos.pop("soat", "") or "").strip().upper()
        if certificado:
            if abono.tipo != "rtm":
                raise serializers.ValidationError({"revision": ["Este abono es para SOAT, no para una RTM."]})
            revision = Revision.objects.filter(certificado=certificado, moto_id=abono.moto_id).first()
            if revision is None:
                raise serializers.ValidationError({"revision": ["No hay una RTM con ese certificado para esta moto."]})
            datos["revision_obj"] = revision
        if poliza:
            if abono.tipo != "soat":
                raise serializers.ValidationError({"soat": ["Este abono es para RTM, no para un SOAT."]})
            soat = Soat.objects.filter(soat=poliza, moto_id=abono.moto_id).first()
            if soat is None:
                raise serializers.ValidationError({"soat": ["No hay un SOAT con esa póliza para esta moto."]})
            datos["soat_obj"] = soat
        return datos
