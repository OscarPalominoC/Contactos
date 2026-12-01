"""Serializers de revisiones RTM y SOAT."""

import re
from datetime import date
from typing import Any

from django.db import transaction
from django.db.models import ForeignObjectRel
from django.utils import timezone
from rest_framework import serializers

from apps.comun.excepciones import Conflicto
from apps.comun.fechas_util import fecha_segura
from apps.comun.serializers import FechasSegurasMixin, SerializerEstricto
from apps.contactos.models import Contacto
from apps.contactos.sarlaft import campos_faltantes
from apps.contactos.serializers import ContactoEscrituraSerializer
from apps.revisiones.models import Revision, Soat
from apps.vehiculos.models import Moto
from apps.vehiculos.serializers import normalizar_placa

ESTADOS_EDITABLES = ["VIGENTE", "DUPLICADO", "ANULADO"]


def _propietario(campo: str) -> serializers.CharField:
    """Dato del titular de la moto; None si la moto o el contacto no existen (legado sin integridad)."""
    return serializers.CharField(source=f"moto.contacto.{campo}", read_only=True, default=None, allow_null=True)


class RevisionSerializer(FechasSegurasMixin, serializers.ModelSerializer):  # type: ignore[type-arg]
    placa = serializers.CharField(source="moto_id", read_only=True)
    estado_actual = serializers.CharField(read_only=True)
    propietario_nip = _propietario("nip")
    propietario_nombre = _propietario("nombre")
    presentante_nip = serializers.CharField(source="presentante_id", read_only=True, allow_null=True)
    presentante_nombre = serializers.CharField(
        source="presentante.nombre", read_only=True, default=None, allow_null=True
    )
    persona_sarlaft_nip = serializers.CharField(source="persona_sarlaft_id", read_only=True, allow_null=True)

    class Meta:
        model = Revision
        fields = [
            "certificado",
            "placa",
            "propietario_nip",
            "propietario_nombre",
            "presentante_nip",
            "presentante_nombre",
            "persona_sarlaft_nip",
            "soat",
            "fecha_soat",
            "fecha_venc_soat",
            "fecha_certificado",
            "fecha_venc_certificado",
            "nro_autodeclaracion_runt",
            "nro_solicitud_runt",
            "nro_certificado_runt",
            "fecha_registro_runt",
            "estado",
            "estado_actual",
            "usuario",
            "fecha_registro",
            "creado_en",
            "actualizado_en",
            "creado_por",
            "actualizado_por",
        ]
        read_only_fields = fields


class RevisionEscrituraSerializer(SerializerEstricto):
    placa = serializers.CharField(max_length=10, write_only=True)
    estado = serializers.ChoiceField(choices=[(e, e) for e in ESTADOS_EDITABLES], default="VIGENTE")
    presentante_diferente = serializers.BooleanField(
        write_only=True, required=False, default=False, help_text="Quien trae la moto no es el propietario."
    )
    presentante = serializers.DictField(
        write_only=True, required=False, help_text="Datos SARLAFT de quien trae la moto (formato de contacto)."
    )

    class Meta:
        model = Revision
        fields = [
            "certificado",
            "placa",
            "soat",
            "fecha_soat",
            "fecha_venc_soat",
            "fecha_certificado",
            "fecha_venc_certificado",
            "nro_autodeclaracion_runt",
            "nro_solicitud_runt",
            "nro_certificado_runt",
            "fecha_registro_runt",
            "estado",
            "presentante_diferente",
            "presentante",
        ]
        extra_kwargs: dict[str, dict[str, Any]] = {"certificado": {"validators": []}}

    def validate_certificado(self, valor: str) -> str:
        limpio = valor.strip().upper()
        if not limpio:
            raise serializers.ValidationError("El número de certificado es obligatorio.")
        actual = getattr(self.instance, "certificado", None)
        if limpio != actual and Revision.objects.filter(certificado=limpio).exists():
            raise Conflicto("Ya existe una revisión con ese certificado.")
        return limpio

    def validate_placa(self, valor: str) -> str:
        limpio = normalizar_placa(valor)
        if not Moto.objects.filter(placa=limpio).exists():
            raise serializers.ValidationError("No existe una moto con esa placa.")
        return limpio

    def validate(self, datos: dict[str, Any]) -> dict[str, Any]:
        if "placa" in datos:
            datos["moto_id"] = datos.pop("placa")
        diferente = datos.pop("presentante_diferente", False)
        bruto = datos.pop("presentante", None)
        self._presentante: ContactoEscrituraSerializer | None = None
        if self.instance is None:
            self._validar_sarlaft(datos["moto_id"], diferente, bruto)
        # Las fechas insalvables guardadas cuentan como vacías (el cliente nunca las vio).
        inicio = datos.get("fecha_certificado") or fecha_segura(getattr(self.instance, "fecha_certificado", None))
        vence = datos.get("fecha_venc_certificado") or fecha_segura(
            getattr(self.instance, "fecha_venc_certificado", None)
        )
        if inicio is not None and vence is None:
            datos["fecha_venc_certificado"] = vence = sugerir_vencimiento(inicio)
        if inicio is not None and vence is not None and vence <= inicio:
            raise serializers.ValidationError(
                {"fecha_venc_certificado": ["El vencimiento debe ser posterior a la fecha del certificado."]}
            )
        return datos

    def _validar_sarlaft(self, placa: str, diferente: bool, bruto: dict[str, Any] | None) -> None:
        """El SARLAFT se toma a quien trae la moto: el presentante (si se marcó) o el propietario."""
        nip_propietario = Moto.objects.filter(placa=placa).values_list("contacto_id", flat=True).first()
        if not diferente and nip_propietario is None:
            raise serializers.ValidationError(
                {
                    "propietario": [
                        "La moto tiene propietario por definir: marque que la trae otra persona "
                        "o asigne el propietario editando la moto."
                    ]
                }
            )
        if not diferente:
            propietario = Contacto.objects.filter(nip=nip_propietario).first()
            faltantes = campos_faltantes(propietario) if propietario else ["nip"]
            if faltantes:
                raise serializers.ValidationError(
                    {"propietario": [f"Actualice el SARLAFT del propietario. Faltan: {', '.join(faltantes)}."]}
                )
            return
        if not bruto:
            raise serializers.ValidationError({"presentante": ["Escriba los datos SARLAFT de quien trae la moto."]})
        nip = re.sub(r"\s+", "", str(bruto.get("nip", ""))).upper()
        if nip and nip == nip_propietario:
            raise serializers.ValidationError(
                {"presentante": ["Es el mismo propietario: desmarque la casilla de persona diferente."]}
            )
        existente = Contacto.objects.filter(nip=nip).first() if nip else None
        presentante = ContactoEscrituraSerializer(
            instance=existente, data=bruto, partial=existente is not None, context=self.context
        )
        if not presentante.is_valid():
            raise serializers.ValidationError({"presentante": presentante.errors})
        self._presentante = presentante

    def create(self, datos: dict[str, Any]) -> Revision:
        if self._presentante is not None:
            datos["presentante"] = guardar_presentante(self._presentante, self.context["request"])
        revision: Revision = super().create(datos)
        return revision

    def update(self, instancia: Revision, datos: dict[str, Any]) -> Revision:
        nuevo = datos.pop("certificado", instancia.certificado)
        with transaction.atomic():
            if nuevo != instancia.certificado:
                instancia = cambiar_llave(instancia, nuevo)
            revision: Revision = super().update(instancia, datos)
        return revision


def cambiar_llave(instancia: Revision | Soat, nueva: str) -> Any:
    """Corrige el número (la llave primaria) y lleva a la nueva llave los abonos y usos que apuntaban a la vieja.

    Las llaves foráneas de PostgreSQL son diferidas: se verifican al confirmar la transacción.
    """
    modelo = type(instancia)
    anterior = instancia.pk
    modelo.objects.select_for_update().filter(pk=anterior).first()
    for relacion in modelo._meta.get_fields():
        # Relaciones inversas (abonos y usos de abonos que apuntan a esta RTM o SOAT).
        if isinstance(relacion, ForeignObjectRel) and not relacion.many_to_many:
            campo = relacion.field
            campo.model._default_manager.filter(**{campo.attname: anterior}).update(**{campo.attname: nueva})
    modelo.objects.filter(pk=anterior).update(**{modelo._meta.pk.attname: nueva})
    return modelo.objects.get(pk=nueva)


def guardar_presentante(serializer: ContactoEscrituraSerializer, request: Any) -> Contacto:
    """Crea o actualiza el contacto de quien trajo la moto. Uno nuevo no recibe llamadas hasta que lo pida."""
    from apps.comun.vistas import _nombre_usuario, auditar

    ahora = timezone.now()
    quien = _nombre_usuario(request)
    if serializer.instance is None:
        extra: dict[str, Any] = {
            "creado_en": ahora,
            "creado_por": quien,
            "actualizado_en": ahora,
            "actualizado_por": quien,
            "usuario": quien,
            "fecha_registro": ahora,
            "contactar_cumpleanos": False,
            "contactar_soat": False,
            "contactar_rtm": False,
        }
        accion = "crear"
    else:
        extra = {"actualizado_en": ahora, "actualizado_por": quien}
        accion = "actualizar"
    contacto: Contacto = serializer.save(**extra)
    auditar(request, accion, contacto, serializer.validated_data)
    return contacto


def sugerir_vencimiento(inicio: date) -> date:
    """Un año después; el 29 de febrero pasa al 28 de febrero."""
    try:
        return inicio.replace(year=inicio.year + 1)
    except ValueError:
        return inicio.replace(year=inicio.year + 1, day=28)


class SoatSerializer(FechasSegurasMixin, serializers.ModelSerializer):  # type: ignore[type-arg]
    placa = serializers.CharField(source="moto_id", read_only=True)
    estado_actual = serializers.CharField(read_only=True)
    aseguradora = serializers.CharField(read_only=True)
    propietario_nip = _propietario("nip")
    propietario_nombre = _propietario("nombre")

    class Meta:
        model = Soat
        fields = [
            "soat",
            "placa",
            "propietario_nip",
            "propietario_nombre",
            "aseguradora",
            "fecha_soat",
            "fecha_venc_soat",
            "estado",
            "estado_actual",
            "usuario",
            "fecha_registro",
            "creado_en",
            "actualizado_en",
            "creado_por",
            "actualizado_por",
        ]
        read_only_fields = fields


class SoatEscrituraSerializer(SerializerEstricto):
    placa = serializers.CharField(max_length=10, write_only=True)
    numero = serializers.CharField(max_length=100, write_only=True, help_text="Número de la póliza.")
    aseguradora = serializers.CharField(max_length=100, write_only=True)
    estado = serializers.ChoiceField(choices=[(e, e) for e in ESTADOS_EDITABLES], default="VIGENTE")

    class Meta:
        model = Soat
        fields = ["numero", "aseguradora", "placa", "fecha_soat", "fecha_venc_soat", "estado"]

    def validate_placa(self, valor: str) -> str:
        limpio = normalizar_placa(valor)
        if not Moto.objects.filter(placa=limpio).exists():
            raise serializers.ValidationError("No existe una moto con esa placa.")
        return limpio

    def validate_numero(self, valor: str) -> str:
        limpio = re.sub(r"\s+", "", valor).upper()
        if not limpio:
            raise serializers.ValidationError("El número de la póliza es obligatorio.")
        return limpio

    def validate_aseguradora(self, valor: str) -> str:
        return " ".join(valor.upper().split()).replace("-", " ")

    def validate(self, datos: dict[str, Any]) -> dict[str, Any]:
        if "placa" in datos:
            datos["moto_id"] = datos.pop("placa")
        numero = datos.pop("numero", None)
        aseguradora = datos.pop("aseguradora", None)
        if self.instance is not None:
            # Al editar se puede corregir solo el número o solo la aseguradora: lo otro se conserva.
            numero_actual, _, aseguradora_actual = self.instance.soat.rpartition("-")
            numero = numero or numero_actual or self.instance.soat
            aseguradora = aseguradora or aseguradora_actual
        if numero and aseguradora:
            clave = f"{numero}-{aseguradora}"
            if clave != getattr(self.instance, "soat", None):
                if Soat.objects.filter(soat=clave).exists():
                    raise Conflicto("Ya existe una póliza con ese número y aseguradora.")
                datos["soat"] = clave
        elif self.instance is None:
            raise serializers.ValidationError("Indique el número y la aseguradora.")
        inicio = datos.get("fecha_soat") or fecha_segura(getattr(self.instance, "fecha_soat", None))
        vence = datos.get("fecha_venc_soat") or fecha_segura(getattr(self.instance, "fecha_venc_soat", None))
        if inicio is not None and vence is None:
            datos["fecha_venc_soat"] = vence = sugerir_vencimiento(inicio)
        if inicio is not None and vence is not None and vence <= inicio:
            raise serializers.ValidationError(
                {"fecha_venc_soat": ["El vencimiento debe ser posterior a la fecha del SOAT."]}
            )
        return datos

    def update(self, instancia: Soat, datos: dict[str, Any]) -> Soat:
        nueva = datos.pop("soat", instancia.soat)
        with transaction.atomic():
            if nueva != instancia.soat:
                instancia = cambiar_llave(instancia, nueva)
            soat: Soat = super().update(instancia, datos)
        return soat
