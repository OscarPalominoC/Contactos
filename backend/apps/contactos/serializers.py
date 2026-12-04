"""Serializers de contactos."""

import re
from datetime import date
from typing import Any

from django.utils import timezone
from rest_framework import serializers

from apps.comun.fechas_util import es_cumpleanos_valido
from apps.comun.serializers import SerializerEstricto
from apps.contactos.models import Contacto
from apps.contactos.sarlaft import CAMPOS_SARLAFT, campos_faltantes, errores_sarlaft

CAMPOS_SIN_SARLAFT = {"contactar_cumpleanos", "contactar_soat", "contactar_rtm", "observaciones"}

PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PATRON_NIP = re.compile(r"[0-9A-Z-]{3,30}")
MENSAJE_NIP = "Use solo números, letras y guiones (3 a 30)."


def normalizar_nip(valor: str) -> str:
    """Quita los espacios y pasa a mayúsculas."""
    return re.sub(r"\s+", "", valor).upper()


def nip_valido(limpio: str) -> bool:
    return PATRON_NIP.fullmatch(limpio) is not None


class ContactoSerializer(serializers.ModelSerializer):  # type: ignore[type-arg]
    mes_nac_nombre = serializers.CharField(source="get_mes_nac_display", read_only=True)
    sarlaft_faltantes = serializers.SerializerMethodField()

    class Meta:
        model = Contacto
        fields = [
            "nip",
            "nombre",
            *CAMPOS_SARLAFT,
            "sarlaft_faltantes",
            "telefono",
            "celular",
            "dia_nac",
            "mes_nac",
            "mes_nac_nombre",
            "direccion",
            "correo",
            "estado",
            "usuario",
            "fecha_registro",
            "cumple_confir",
            "contactar_cumpleanos",
            "contactar_soat",
            "contactar_rtm",
            "observaciones",
            "creado_en",
            "actualizado_en",
            "creado_por",
            "actualizado_por",
        ]
        read_only_fields = fields

    def get_sarlaft_faltantes(self, obj: Contacto) -> list[str]:
        return campos_faltantes(obj)


class ContactoEscrituraSerializer(SerializerEstricto):
    class Meta:
        model = Contacto
        fields = [
            "nip",
            *CAMPOS_SARLAFT,
            "telefono",
            "celular",
            "dia_nac",
            "mes_nac",
            "direccion",
            "correo",
            "estado",
            "cumple_confir",
            "contactar_cumpleanos",
            "contactar_soat",
            "contactar_rtm",
            "observaciones",
        ]
        extra_kwargs: dict[str, dict[str, Any]] = {"nip": {"validators": []}}

    def validate_nip(self, valor: str) -> str:
        limpio = normalizar_nip(valor)
        if not nip_valido(limpio):
            raise serializers.ValidationError(MENSAJE_NIP)
        if self.instance is not None and limpio != self.instance.nip:
            raise serializers.ValidationError("El documento no se puede cambiar.")
        if self.instance is None and Contacto.objects.filter(nip=limpio).exists():
            from apps.comun.excepciones import Conflicto

            raise Conflicto("Ya existe un contacto con ese documento.")
        return limpio

    def validate_nombres(self, valor: str) -> str:
        return " ".join(valor.upper().split())

    def validate_apellidos(self, valor: str) -> str:
        return " ".join(valor.upper().split())

    def validate_ciudad(self, valor: str) -> str:
        return " ".join(valor.split()).title()

    def validate_fecha_nacimiento(self, valor: date | None) -> date | None:
        if valor is not None and not date(1900, 1, 1) <= valor <= timezone.localdate():
            raise serializers.ValidationError("Escriba una fecha de nacimiento real.")
        return valor

    def validate_correo(self, valor: str) -> str:
        limpio = valor.strip().lower()
        if limpio and not PATRON_CORREO.match(limpio):
            raise serializers.ValidationError("Escriba un correo válido, por ejemplo nombre@dominio.com.")
        return limpio

    def validate_dia_nac(self, valor: int | None) -> int | None:
        if valor is not None and not 1 <= valor <= 31:
            raise serializers.ValidationError("El día debe estar entre 1 y 31.")
        return valor

    def validate(self, datos: dict[str, Any]) -> dict[str, Any]:
        self._validar_sarlaft(datos)
        if "nombres" in datos or "apellidos" in datos:
            nombres = datos.get("nombres", getattr(self.instance, "nombres", ""))
            apellidos = datos.get("apellidos", getattr(self.instance, "apellidos", ""))
            datos["nombre"] = f"{nombres} {apellidos}".strip()
        if datos.get("fecha_nacimiento") is not None:
            datos["dia_nac"] = datos["fecha_nacimiento"].day
            datos["mes_nac"] = datos["fecha_nacimiento"].month
        for campo in ("telefono", "celular", "direccion"):
            if campo in datos:
                datos[campo] = " ".join(str(datos[campo]).split())
        dia = datos.get("dia_nac", getattr(self.instance, "dia_nac", None))
        mes = datos.get("mes_nac", getattr(self.instance, "mes_nac", None))
        if dia is not None and mes is not None and not es_cumpleanos_valido(dia, mes):
            # Fecha inexistente (p. ej. 31 de febrero, centinela del legado): no se generan llamadas de cumpleaños.
            datos["contactar_cumpleanos"] = False
        return datos

    def _validar_sarlaft(self, datos: dict[str, Any]) -> None:
        """Al crear y al editar el contacto debe quedar completo; cambiar solo preferencias u observaciones no lo exige."""
        if self.instance is not None and set(datos) <= CAMPOS_SIN_SARLAFT:
            return
        final = {campo: datos.get(campo, getattr(self.instance, campo, "")) for campo in CAMPOS_SARLAFT}
        errores = errores_sarlaft(final)
        if errores:
            raise serializers.ValidationError(errores)
