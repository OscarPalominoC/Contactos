"""Revisiones técnico-mecánicas (RTM) y pólizas SOAT."""

from datetime import date, datetime, timedelta
from typing import Any

from django.db import models
from django.utils import timezone

from apps.comun.fechas_util import fecha_segura
from apps.comun.models import Auditable

ESTADOS_DOCUMENTO = [
    ("VIGENTE", "Vigente"),
    ("VENCIDO", "Vencido"),
    ("DUPLICADO", "Duplicado"),
    ("ANULADO", "Anulado"),
    ("NO", "No (valor legado)"),
]
ESTADOS_MANUALES = {"DUPLICADO", "ANULADO", "NO"}
RESULTADOS = [("APROBADA", "Aprobada"), ("RECHAZADA", "Rechazada")]
DIAS_REINGRESO = 15  # plazo, desde la revisión, para completar una RTM rechazada


def fecha_revision_por_defecto(fecha_certificado: date | None, fecha_registro: datetime | None) -> date | None:
    """Día de la primera visita de una RTM aprobada: el del certificado o, si falta, el del registro."""
    if fecha_certificado is not None:
        return fecha_certificado
    if fecha_registro is not None:
        return timezone.localdate(fecha_registro)
    return None


def estado_calculado(estado_guardado: str, vencimiento: date | None) -> str:
    """VIGENTE/VENCIDO se calculan con la fecha de vencimiento; DUPLICADO y ANULADO los marca un usuario."""
    if estado_guardado in ESTADOS_MANUALES:
        return estado_guardado
    if vencimiento is not None and fecha_segura(vencimiento) is None:
        return "VENCIDO"  # vencimiento basura del legado (3017, 1899…): no se puede afirmar que esté vigente
    if vencimiento is None:
        return estado_guardado or "VENCIDO"
    return "VIGENTE" if vencimiento >= timezone.localdate() else "VENCIDO"


class Revision(Auditable):
    """Sucesor de `revision`."""

    id = models.BigAutoField(primary_key=True)
    certificado = models.CharField(max_length=45, null=True, blank=True, unique=True)
    soat = models.CharField(max_length=45, blank=True, default="")
    fecha_soat = models.DateField(null=True, blank=True)
    fecha_venc_soat = models.DateField(null=True, blank=True)
    fecha_certificado = models.DateField(null=True, blank=True)
    fecha_venc_certificado = models.DateField(null=True, blank=True, db_index=True)
    resultado = models.CharField(max_length=10, choices=RESULTADOS, default="APROBADA", db_index=True)
    fecha_revision = models.DateField(
        null=True, blank=True, db_index=True, help_text="Día de la primera visita de la moto a la revisión."
    )
    fecha_reingreso = models.DateField(
        null=True, blank=True, help_text="Día en que la moto volvió a completar la RTM rechazada."
    )
    moto = models.ForeignKey(
        "vehiculos.Moto", on_delete=models.PROTECT, db_constraint=False, db_column="placa", related_name="revisiones"
    )
    presentante = models.ForeignKey(
        "contactos.Contacto",
        on_delete=models.PROTECT,
        db_column="nip_presentante",
        related_name="rtm_presentadas",
        null=True,
        blank=True,
        help_text="Quien trajo la moto, si no es el propietario. El SARLAFT se toma a esta persona.",
    )
    nro_autodeclaracion_runt = models.CharField(max_length=50, blank=True, default="")
    nro_solicitud_runt = models.CharField(max_length=50, blank=True, default="")
    nro_certificado_runt = models.CharField(max_length=50, blank=True, default="")
    fecha_registro_runt = models.DateField(null=True, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADOS_DOCUMENTO, default="VIGENTE", db_index=True)
    fecha_registro = models.DateTimeField(null=True, blank=True, db_index=True)
    usuario = models.CharField("registrado por", max_length=255, blank=True, default="")

    class Meta:
        db_table = "revisiones_revision"
        ordering = ["-fecha_certificado"]
        verbose_name = "revisión RTM"
        verbose_name_plural = "revisiones RTM"
        constraints = [
            models.CheckConstraint(condition=~models.Q(certificado=""), name="revision_certificado_no_vacio"),
            models.CheckConstraint(
                condition=models.Q(resultado="APROBADA")
                | models.Q(
                    certificado__isnull=True,
                    fecha_certificado__isnull=True,
                    fecha_venc_certificado__isnull=True,
                    fecha_revision__isnull=False,
                ),
                name="revision_rechazada_sin_certificado",
            ),
            models.CheckConstraint(
                condition=models.Q(fecha_reingreso__isnull=True)
                | models.Q(fecha_revision__isnull=False, fecha_reingreso__gte=models.F("fecha_revision")),
                name="revision_reingreso_despues_de_revision",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.certificado or 'sin certificado'} ({self.moto_id})"

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Una RTM aprobada sin fecha de revisión toma la de su certificado (o la de su registro)."""
        if self.fecha_revision is None and self.resultado == "APROBADA":
            self.fecha_revision = fecha_revision_por_defecto(self.fecha_certificado, self.fecha_registro)
            actualizables = kwargs.get("update_fields")
            if actualizables is not None and self.fecha_revision is not None:
                kwargs["update_fields"] = {*actualizables, "fecha_revision"}
        super().save(*args, **kwargs)

    @property
    def estado_actual(self) -> str:
        if self.resultado == "RECHAZADA" and self.estado not in ESTADOS_MANUALES:
            return "RECHAZADA"
        return estado_calculado(self.estado, self.fecha_venc_certificado)

    @property
    def reingreso_hasta(self) -> date | None:
        """Último día para el reingreso de una RTM rechazada que aún no lo tuvo."""
        if self.resultado != "RECHAZADA" or self.fecha_reingreso is not None or self.fecha_revision is None:
            return None
        return self.fecha_revision + timedelta(days=DIAS_REINGRESO)

    @property
    def reingreso_disponible(self) -> bool:
        hasta = self.reingreso_hasta
        return hasta is not None and self.estado not in ESTADOS_MANUALES and timezone.localdate() <= hasta

    @property
    def persona_sarlaft_id(self) -> str | None:
        """Documento de la persona a la que se le toma el SARLAFT: el presentante o, si no hay, el propietario."""
        # None solo si la moto ya tiene propietario por definir y la RTM no registró quién la trajo.
        return self.presentante_id or self.moto.contacto_id


class Soat(Auditable):
    """Sucesor de `soat1`. La clave es `numero-ASEGURADORA`."""

    soat = models.CharField("póliza", max_length=255, primary_key=True)
    fecha_soat = models.DateField(null=True, blank=True)
    fecha_venc_soat = models.DateField(null=True, blank=True, db_index=True)
    moto = models.ForeignKey(
        "vehiculos.Moto",
        on_delete=models.PROTECT,
        db_constraint=False,
        db_column="placa",
        related_name="soats",
        null=True,
        blank=True,
    )
    estado = models.CharField(max_length=20, choices=ESTADOS_DOCUMENTO, default="VIGENTE", db_index=True)
    usuario = models.CharField("registrado por", max_length=255, blank=True, default="")
    fecha_registro = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        db_table = "revisiones_soat"
        ordering = ["-fecha_soat"]
        verbose_name = "SOAT"
        verbose_name_plural = "SOAT"

    def __str__(self) -> str:
        return self.soat

    @property
    def aseguradora(self) -> str:
        return self.soat.rsplit("-", 1)[1] if "-" in self.soat else ""

    @property
    def estado_actual(self) -> str:
        return estado_calculado(self.estado, self.fecha_venc_soat)
