"""Serializers de revisiones RTM y SOAT."""

import re
from datetime import date
from typing import Any

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers

from apps.comun.excepciones import Conflicto
from apps.comun.fechas_util import fecha_segura
from apps.comun.llaves import cambiar_llave
from apps.comun.serializers import FechasSegurasMixin, SerializerEstricto
from apps.contactos.models import Contacto
from apps.contactos.sarlaft import campos_faltantes
from apps.contactos.serializers import ContactoEscrituraSerializer
from apps.revisiones.models import RESULTADOS, Revision, Soat
from apps.vehiculos.models import Moto
from apps.vehiculos.serializers import normalizar_placa

ESTADOS_EDITABLES = ["VIGENTE", "DUPLICADO", "ANULADO"]
CAMPOS_RUNT = ("nro_autodeclaracion_runt", "nro_solicitud_runt", "nro_certificado_runt")
CAMPOS_APROBACION = (
    "certificado",
    "fecha_certificado",
    "fecha_venc_certificado",
    *CAMPOS_RUNT,
    "fecha_registro_runt",
)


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
    reingreso_disponible = serializers.BooleanField(read_only=True)
    reingreso_hasta = serializers.DateField(read_only=True, allow_null=True)

    class Meta:
        model = Revision
        fields = [
            "id",
            "certificado",
            "placa",
            "propietario_nip",
            "propietario_nombre",
            "presentante_nip",
            "presentante_nombre",
            "persona_sarlaft_nip",
            "resultado",
            "fecha_revision",
            "fecha_reingreso",
            "reingreso_disponible",
            "reingreso_hasta",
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


def normalizar_certificado(valor: str | None) -> str | None:
    """Mayúsculas y sin espacios en los extremos; un certificado vacío es `None`."""
    return (valor or "").strip().upper() or None


class RevisionEscrituraSerializer(SerializerEstricto):
    certificado = serializers.CharField(max_length=45, required=False, allow_null=True, allow_blank=True)
    resultado = serializers.ChoiceField(choices=RESULTADOS, required=False)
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
            "resultado",
            "fecha_revision",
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

    def validate_certificado(self, valor: str | None) -> str | None:
        return normalizar_certificado(valor)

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
        self._rechazar_cambio_tras_reingreso(datos)
        if (
            self.instance is not None
            and self.instance.resultado == "RECHAZADA"
            and datos.get("resultado") == "APROBADA"
        ):
            raise serializers.ValidationError(
                {"resultado": ["Para aprobar una revisión rechazada use «Reingreso» (una vez, dentro de 15 días)."]}
            )
        resultado = datos.get("resultado") or getattr(self.instance, "resultado", "APROBADA")
        if resultado == "APROBADA":
            self._rechazar_certificado_repetido(datos.get("certificado"))
        if self.instance is None:
            self._validar_sarlaft(datos["moto_id"], diferente, bruto)
        if resultado == "RECHAZADA":
            self._validar_rechazada(datos)
            return datos
        self._validar_aprobada(datos)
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

    def _rechazar_cambio_tras_reingreso(self, datos: dict[str, Any]) -> None:
        """Una RTM ya reingresada conserva su resultado y sus fechas de revisión y de certificado."""
        if self.instance is None or self.instance.fecha_reingreso is None:
            return
        cambiados = {
            campo: ["Después del reingreso este dato no se cambia."]
            for campo in ("resultado", "fecha_revision", "fecha_certificado")
            if datos.get(campo) is not None and datos[campo] != getattr(self.instance, campo)
        }
        if cambiados:
            raise serializers.ValidationError(cambiados)

    def _rechazar_certificado_repetido(self, certificado: str | None) -> None:
        """Un certificado ya usado por otra RTM es un conflicto (409), antes que cualquier otra validación."""
        if not certificado or certificado == getattr(self.instance, "certificado", None):
            return
        repetido = Revision.objects.filter(certificado=certificado)
        if self.instance is not None:
            repetido = repetido.exclude(pk=self.instance.pk)
        if repetido.exists():
            raise Conflicto("Ya existe una revisión con ese certificado.")

    def _validar_rechazada(self, datos: dict[str, Any]) -> None:
        """La rechazada no lleva certificado, fechas del certificado ni RUNT; sí la fecha de la revisión."""
        sobran = {
            campo: ["Una revisión rechazada no lleva este dato."]
            for campo in CAMPOS_APROBACION
            if datos.get(campo) not in (None, "")
        }
        if sobran:
            raise serializers.ValidationError(sobran)
        for campo in CAMPOS_APROBACION:
            datos[campo] = "" if campo in CAMPOS_RUNT else None
        fecha = datos["fecha_revision"] if "fecha_revision" in datos else getattr(self.instance, "fecha_revision", None)
        if fecha is None:
            raise serializers.ValidationError({"fecha_revision": ["Escriba la fecha de la revisión."]})
        if fecha > timezone.localdate():
            raise serializers.ValidationError({"fecha_revision": ["La fecha de la revisión no puede ser futura."]})
        anterior = self.instance
        if (
            anterior is not None
            and anterior.resultado == "APROBADA"
            and (anterior.abonos.exists() or anterior.usos_abonos.exists())
        ):
            raise Conflicto("La revisión tiene abonos asociados: no puede quedar rechazada.")

    def _validar_aprobada(self, datos: dict[str, Any]) -> None:
        """La aprobada exige certificado y su fecha; su `fecha_revision` es la del certificado."""
        anterior = self.instance
        certificado = datos["certificado"] if "certificado" in datos else getattr(anterior, "certificado", None)
        inicio = datos.get("fecha_certificado") or fecha_segura(getattr(anterior, "fecha_certificado", None))
        exige = anterior is None or "certificado" in datos
        errores: dict[str, list[str]] = {}
        if exige and not certificado:
            errores["certificado"] = ["El número de certificado es obligatorio."]
        if exige and inicio is None:
            errores["fecha_certificado"] = ["Escriba la fecha del certificado."]
        if errores:
            raise serializers.ValidationError(errores)
        if anterior is not None and anterior.fecha_reingreso is not None:
            return  # tras el reingreso la fecha de la revisión es la de la primera visita
        revision = datos.get("fecha_revision")
        if revision is not None and revision != inicio:
            raise serializers.ValidationError(
                {"fecha_revision": ["En una revisión aprobada es la fecha del certificado."]}
            )
        cambia_fecha = "fecha_certificado" in datos and datos["fecha_certificado"] != getattr(
            anterior, "fecha_certificado", None
        )
        if inicio is not None and (anterior is None or cambia_fecha):
            datos["fecha_revision"] = inicio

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
        try:
            with transaction.atomic():
                revision: Revision = super().create(datos)
        except IntegrityError as error:
            raise _conflicto_de_certificado(error) from error
        return revision

    def update(self, instancia: Revision, datos: dict[str, Any]) -> Revision:
        try:
            with transaction.atomic():
                revision: Revision = super().update(instancia, datos)
        except IntegrityError as error:
            raise _conflicto_de_certificado(error) from error
        return revision


def _conflicto_de_certificado(error: IntegrityError) -> Exception:
    """Una carrera entre dos registros del mismo certificado la resuelve la base: se responde como un conflicto."""
    if "revisiones_revision_certificado_key" in str(error):
        return Conflicto("Ya existe una revisión con ese certificado.")
    return error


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
